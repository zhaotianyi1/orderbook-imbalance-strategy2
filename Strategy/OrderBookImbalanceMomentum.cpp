#ifdef _WIN32
   #include "stdafx.h"
#endif

#include "OrderBookImbalanceMomentum.h"
#include <Utilities/Cast.h>
#include <Utilities/utils.h>
#include <math.h>
#include <iostream>
#include <sstream>
#include <cassert>
#include <numeric>

using namespace RCM::StrategyStudio;
using namespace RCM::StrategyStudio::MarketModels;
using namespace RCM::StrategyStudio::Utilities;
using namespace std;

OrderBookImbalanceMomentum::OrderBookImbalanceMomentum(
    StrategyID strategyID, 
    const std::string& strategyName, 
    const std::string& groupName)
    : Strategy(strategyID, strategyName, groupName),
      book_depth_(5),
      imbalance_window_(20),
      signal_threshold_(1.5),
      confirmation_ticks_(3),
      min_volatility_(0.0001),
      target_ticks_(2.0),
      max_loss_ticks_(3.0),
      max_hold_seconds_(30),
      max_position_(100),
      account_risk_per_trade_(0.002),
      max_daily_loss_(5000.0),
      max_spread_ticks_(5.0),
      max_consecutive_losses_(5),
      debug_(true),
      current_strategy_time_(boost::posix_time::not_a_date_time)
{
}

OrderBookImbalanceMomentum::~OrderBookImbalanceMomentum()
{
}

void OrderBookImbalanceMomentum::OnResetStrategyState()
{
    instrument_states_.clear();
    LogDebug("Strategy state reset");
}

void OrderBookImbalanceMomentum::DefineStrategyParams()
{
    params().CreateParam(CreateStrategyParamArgs("book_depth", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_INT, book_depth_));
    params().CreateParam(CreateStrategyParamArgs("imbalance_window", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_INT, imbalance_window_));
    params().CreateParam(CreateStrategyParamArgs("signal_threshold", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_DOUBLE, signal_threshold_));
    params().CreateParam(CreateStrategyParamArgs("confirmation_ticks", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_INT, confirmation_ticks_));
    params().CreateParam(CreateStrategyParamArgs("min_volatility", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_DOUBLE, min_volatility_));
    params().CreateParam(CreateStrategyParamArgs("target_ticks", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_DOUBLE, target_ticks_));
    params().CreateParam(CreateStrategyParamArgs("max_loss_ticks", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_DOUBLE, max_loss_ticks_));
    params().CreateParam(CreateStrategyParamArgs("max_hold_seconds", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_INT, max_hold_seconds_));
    params().CreateParam(CreateStrategyParamArgs("max_position", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_INT, max_position_));
    params().CreateParam(CreateStrategyParamArgs("account_risk_per_trade", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_DOUBLE, account_risk_per_trade_));
    params().CreateParam(CreateStrategyParamArgs("max_daily_loss", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_DOUBLE, max_daily_loss_));
    params().CreateParam(CreateStrategyParamArgs("max_spread_ticks", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_DOUBLE, max_spread_ticks_));
    params().CreateParam(CreateStrategyParamArgs("max_consecutive_losses", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_INT, max_consecutive_losses_));
    params().CreateParam(CreateStrategyParamArgs("debug", STRATEGY_PARAM_TYPE_RUNTIME, VALUE_TYPE_BOOL, debug_));
}

void OrderBookImbalanceMomentum::DefineStrategyCommands()
{
}

void OrderBookImbalanceMomentum::RegisterForStrategyEvents(
    StrategyEventRegister* eventRegister, 
    DateType currDate)
{
    for (SymbolSetConstIter it = symbols_begin(); it != symbols_end(); ++it) {
        eventRegister->RegisterForMarketData(*it);
    }

    for (InstrumentSetConstIter it = instrument_begin(); it != instrument_end(); ++it) {
        const Instrument* instrument = it->second;
        instrument_states_.emplace(instrument, InstrumentState());
    }
    
    LogDebug("Strategy events registered");
}

void OrderBookImbalanceMomentum::OnParamChanged(StrategyParam& param)
{
    LogDebug("Parameter changed: " + param.param_name());
}

void OrderBookImbalanceMomentum::OnTrade(const TradeDataEventMsg& msg)
{
    current_strategy_time_ = msg.adapter_time();
    
    const Instrument* instrument = &msg.instrument();
    double price = msg.trade().price();
    
    auto& state = instrument_states_[instrument];
    
    state.price_history.push_back(price);
    if (state.price_history.size() > imbalance_window_) {
        state.price_history.pop_front();
    }
    
    switch(state.status) {
        case InstrumentState::IDLE:
        {
            if (ShouldEmergencyFlatten(instrument)) {
                EmergencyFlatten(instrument);
                state.status = InstrumentState::COOLDOWN;
                break;
            }
            
            int signal = GenerateSignal(instrument);
            
            if (signal != 0 && IsSignalConfirmed(instrument, signal)) {
                if (IsSafeToTrade(instrument)) {
                    ProcessEntry(instrument, signal);
                    state.status = InstrumentState::IN_POSITION;
                }
            }
            break;
        }
        
        case InstrumentState::IN_POSITION:
        {
            CheckAndProcessExit(instrument, price);
            break;
        }
        
        case InstrumentState::COOLDOWN:
        {
            state.status = InstrumentState::IDLE;
            break;
        }
        
        default:
            break;
    }
}

void OrderBookImbalanceMomentum::OnTopQuote(const QuoteEventMsg& msg)
{
    const Instrument* instrument = &msg.instrument();
    
    double imbalance = CalculateOrderBookImbalance(instrument);
    UpdateAndCalculateSignal(instrument, imbalance);
}

void OrderBookImbalanceMomentum::OnBar(const BarEventMsg& msg)
{
}

void OrderBookImbalanceMomentum::OnOrderUpdate(const OrderUpdateEventMsg& msg)
{
    const Instrument* instrument = &msg.instrument();
    auto& state = instrument_states_[instrument];
    
    OrderID order_id = msg.order().order_id();
    
    if (msg.update_type() == UPDATE_TYPE_FILLED) {
        double fill_price = msg.fill_price();
        int fill_size = msg.order().traded_size();
        
        state.active_orders.erase(order_id);
        
        if (state.status == InstrumentState::IN_POSITION && state.entry_price == 0) {
            state.entry_price = fill_price;
            
            double tick_size = instrument->min_tick_size();
            if (state.position_side == 1) {
                state.target_price = state.entry_price + (target_ticks_ * tick_size);
                state.stop_loss_price = state.entry_price - (max_loss_ticks_ * tick_size);
            } else {
                state.target_price = state.entry_price - (target_ticks_ * tick_size);
                state.stop_loss_price = state.entry_price + (max_loss_ticks_ * tick_size);
            }
        }
        
        if (state.status == InstrumentState::EXITING) {
            double pnl = 0;
            if (state.position_side == 1) {
                pnl = (fill_price - state.entry_price) * fill_size;
            } else if (state.position_side == -1) {
                pnl = (state.entry_price - fill_price) * fill_size;
            }
            
            state.daily_pnl += pnl;
            
            if (pnl < 0) {
                state.consecutive_losses++;
            } else {
                state.consecutive_losses = 0;
            }
            
            state.status = InstrumentState::IDLE;
            state.position_side = 0;
            state.entry_price = 0;
        }
    }
    else if (msg.update_type() == UPDATE_TYPE_CANCELLED || 
             msg.update_type() == UPDATE_TYPE_REJECTED) {
        state.active_orders.erase(order_id);
    }
}

double OrderBookImbalanceMomentum::CalculateOrderBookImbalance(const Instrument* instrument)
{
    const Quote& quote = instrument->top_quote();
    
    if (!quote.bid_side().IsValid() || !quote.ask_side().IsValid()) {
        return 0.0;
    }
    
    double total_bid_size = quote.bid_side().size();
    double total_ask_size = quote.ask_side().size();
    
    double total_size = total_bid_size + total_ask_size;
    if (total_size == 0) {
        return 0.0;
    }
    
    return (total_bid_size - total_ask_size) / total_size;
}

double OrderBookImbalanceMomentum::UpdateAndCalculateSignal(
    const Instrument* instrument, 
    double imbalance)
{
    auto& state = instrument_states_[instrument];
    
    state.imbalance_history.push_back(imbalance);
    if (state.imbalance_history.size() > imbalance_window_) {
        state.imbalance_history.pop_front();
    }
    
    if (state.imbalance_history.size() < imbalance_window_) {
        return 0.0;
    }
    
    double sum = std::accumulate(state.imbalance_history.begin(), 
                                 state.imbalance_history.end(), 0.0);
    double mean = sum / state.imbalance_history.size();
    
    double sq_sum = 0.0;
    for (double val : state.imbalance_history) {
        sq_sum += (val - mean) * (val - mean);
    }
    double std_dev = sqrt(sq_sum / state.imbalance_history.size());
    
    if (std_dev == 0) {
        return 0.0;
    }
    
    return (imbalance - mean) / std_dev;
}

int OrderBookImbalanceMomentum::GenerateSignal(const Instrument* instrument)
{
    auto& state = instrument_states_[instrument];
    
    if (state.imbalance_history.size() < imbalance_window_) {
        return 0;
    }
    
    double current_imbalance = state.imbalance_history.back();
    double z_score = UpdateAndCalculateSignal(instrument, current_imbalance);
    
    double volatility = CalculateVolatility(instrument);
    if (volatility < min_volatility_) {
        return 0;
    }
    
    if (z_score > signal_threshold_) {
        return 1;
    } else if (z_score < -signal_threshold_) {
        return -1;
    }
    
    return 0;
}

bool OrderBookImbalanceMomentum::IsSignalConfirmed(const Instrument* instrument, int signal)
{
    auto& state = instrument_states_[instrument];
    
    if (signal == state.last_signal) {
        state.consecutive_signal_ticks++;
    } else {
        state.consecutive_signal_ticks = 1;
        state.last_signal = signal;
    }
    
    return state.consecutive_signal_ticks >= confirmation_ticks_;
}

bool OrderBookImbalanceMomentum::IsSafeToTrade(const Instrument* instrument)
{
    const Quote& quote = instrument->top_quote();
    if (!quote.bid_side().IsValid() || !quote.ask_side().IsValid()) {
        return false;
    }
    
    double spread = quote.ask() - quote.bid();
    double tick_size = instrument->min_tick_size();
    if (spread > max_spread_ticks_ * tick_size) {
        return false;
    }
    
    double current_position = portfolio().position(instrument);
    if (abs(current_position) >= max_position_) {
        return false;
    }
    
    auto& state = instrument_states_[instrument];
    if (state.daily_pnl < -max_daily_loss_) {
        return false;
    }
    
    if (state.consecutive_losses >= max_consecutive_losses_) {
        return false;
    }
    
    return true;
}

double OrderBookImbalanceMomentum::CalculateVolatility(const Instrument* instrument)
{
    auto& state = instrument_states_[instrument];
    
    if (state.price_history.size() < 2) {
        return 0.0;
    }
    
    double sum = std::accumulate(state.price_history.begin(), 
                                 state.price_history.end(), 0.0);
    double mean = sum / state.price_history.size();
    
    double sq_sum = 0.0;
    for (double price : state.price_history) {
        sq_sum += (price - mean) * (price - mean);
    }
    
    return sqrt(sq_sum / state.price_history.size());
}

int OrderBookImbalanceMomentum::CalculatePositionSize(const Instrument* instrument)
{
    double tick_size = instrument->min_tick_size();
    double max_loss_dollars = max_loss_ticks_ * tick_size;
    
    if (max_loss_dollars == 0) {
        return 1;
    }
    
    double cash_balance = portfolio().cash();
    double risk_amount = account_risk_per_trade_ * cash_balance;
    int position_size = static_cast<int>(risk_amount / max_loss_dollars);
    
    return std::max(1, std::min(position_size, max_position_));
}

bool OrderBookImbalanceMomentum::ShouldEmergencyFlatten(const Instrument* instrument)
{
    auto& state = instrument_states_[instrument];
    
    if (state.daily_pnl < -max_daily_loss_) {
        return true;
    }
    
    if (state.consecutive_losses >= max_consecutive_losses_) {
        return true;
    }
    
    return false;
}

void OrderBookImbalanceMomentum::ProcessEntry(const Instrument* instrument, int signal)
{
    auto& state = instrument_states_[instrument];
    
    int position_size = CalculatePositionSize(instrument);
    bool is_buy = (signal == 1);
    
    SendMarketOrder(instrument, is_buy, position_size);
    
    state.position_side = signal;
    state.entry_time = current_strategy_time_;
    state.entry_price = 0;
}

void OrderBookImbalanceMomentum::CheckAndProcessExit(
    const Instrument* instrument, 
    double current_price)
{
    if (ShouldExit(instrument, current_price)) {
        auto& state = instrument_states_[instrument];
        
        CancelAllOrders(instrument);
        
        double current_position = portfolio().position(instrument);
        if (current_position != 0) {
            bool is_buy = (current_position < 0);
            int quantity = abs(current_position);
            
            SendMarketOrder(instrument, is_buy, quantity);
            
            state.status = InstrumentState::EXITING;
        }
    }
}

bool OrderBookImbalanceMomentum::ShouldExit(
    const Instrument* instrument, 
    double current_price)
{
    auto& state = instrument_states_[instrument];
    
    if (state.status != InstrumentState::IN_POSITION || state.entry_price == 0) {
        return false;
    }
    
    if (state.position_side == 1) {
        if (current_price >= state.target_price) {
            return true;
        }
        if (current_price <= state.stop_loss_price) {
            return true;
        }
    } else {
        if (current_price <= state.target_price) {
            return true;
        }
        if (current_price >= state.stop_loss_price) {
            return true;
        }
    }
    
    if (state.entry_time != boost::posix_time::not_a_date_time) {
        boost::posix_time::time_duration duration = 
            current_strategy_time_ - state.entry_time;
        if (duration.total_seconds() >= max_hold_seconds_) {
            return true;
        }
    }
    
    return false;
}

void OrderBookImbalanceMomentum::SendMarketOrder(
    const Instrument* instrument, 
    bool is_buy, 
    int quantity)
{
    OrderParams params(*instrument,
                      quantity,
                      is_buy ? 0 : 99999,
                      is_buy ? 99999 : 0,
                      is_buy ? MARKET_BUY : MARKET_SELL);
    
    OrderID order_id = SendOrder(params);
    
    auto& state = instrument_states_[instrument];
    state.active_orders.insert(order_id);
}

void OrderBookImbalanceMomentum::SendLimitOrder(
    const Instrument* instrument, 
    bool is_buy, 
    int quantity, 
    double price)
{
    OrderParams params(*instrument,
                      quantity,
                      is_buy ? price : 0,
                      is_buy ? 0 : price,
                      is_buy ? MARKET_BUY : MARKET_SELL);
    
    OrderID order_id = SendOrder(params);
    
    auto& state = instrument_states_[instrument];
    state.active_orders.insert(order_id);
}

void OrderBookImbalanceMomentum::CancelAllOrders(const Instrument* instrument)
{
    auto& state = instrument_states_[instrument];
    
    for (const auto& order_id : state.active_orders) {
        CancelOrder(order_id);
    }
}

void OrderBookImbalanceMomentum::EmergencyFlatten(const Instrument* instrument)
{
    auto& state = instrument_states_[instrument];
    
    CancelAllOrders(instrument);
    
    double position = portfolio().position(instrument);
    if (position != 0) {
        bool is_buy = (position < 0);
        int quantity = abs(position);
        
        SendMarketOrder(instrument, is_buy, quantity);
    }
    
    state.status = InstrumentState::COOLDOWN;
}

void OrderBookImbalanceMomentum::LogDebug(const std::string& message)
{
    if (debug_) {
        logger().LogToClient(LOGLEVEL_INFO, message);
    }
}

