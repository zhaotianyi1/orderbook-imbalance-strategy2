#pragma once

#ifndef _STRATEGY_STUDIO_LIB_ORDER_BOOK_IMBALANCE_MOMENTUM_STRATEGY_H_
#define _STRATEGY_STUDIO_LIB_ORDER_BOOK_IMBALANCE_MOMENTUM_STRATEGY_H_

#ifdef _WIN32
    #define _STRATEGY_EXPORTS __declspec(dllexport)
#else
    #ifndef _STRATEGY_EXPORTS
    #define _STRATEGY_EXPORTS
    #endif
#endif

#include <Strategy.h>
#include "FillInfo.h"
#include "AllEventMsg.h"
#include "ExecutionTypes.h"
#include <Analytics/ScalarRollingWindow.h>
#include <MarketModels/Instrument.h>
#include <Utilities/ParseConfig.h>

#include <algorithm>
#include <unordered_map>
#include <deque>
#include <vector>
#include <numeric>

using namespace RCM::StrategyStudio;

/**
 * @brief Instrument state tracking structure
 * 
 * Manages the state machine and data for each traded instrument
 */
struct InstrumentState {
    /**
     * @enum Status
     * @brief Trading state machine states
     */
    enum Status {
        IDLE,           // Waiting for signal, no position
        SIGNAL_ACTIVE,  // Signal detected, preparing entry
        IN_POSITION,    // Active position held
        EXITING,        // Exit orders working
        COOLDOWN        // Post-trade cooldown period
    };

    InstrumentState() : 
        status(IDLE),
        position_side(0),
        entry_price(0),
        entry_time(boost::posix_time::not_a_date_time),
        target_price(0),
        stop_loss_price(0),
        consecutive_signal_ticks(0),
        last_signal(0),
        market_order_id(0),
        limit_order_id(0),
        daily_pnl(0),
        consecutive_losses(0) {}

    // State machine
    Status status;
    
    // Position tracking
    int position_side;              // 1 = long, -1 = short, 0 = flat
    double entry_price;             // Entry price for current position
    TimeType entry_time;            // Time when position was entered
    double target_price;            // Take profit target
    double stop_loss_price;         // Stop loss level
    
    // Signal tracking
    int consecutive_signal_ticks;   // Number of consecutive ticks with same signal
    int last_signal;                // Last signal value: 1, -1, or 0
    
    // Order tracking
    OrderID market_order_id;        // Active market order ID
    OrderID limit_order_id;         // Active limit order ID
    std::set<OrderID> active_orders; // All active orders
    
    // Risk tracking
    double daily_pnl;               // Daily cumulative PnL
    int consecutive_losses;         // Consecutive losing trades
    
    // Order book imbalance data
    std::deque<double> imbalance_history;  // Rolling window of imbalance values
    std::deque<double> price_history;      // Rolling window of prices for volatility
};

/**
 * @class OrderBookImbalanceMomentum
 * @brief High-frequency momentum strategy based on order book imbalance
 */
class OrderBookImbalanceMomentum : public Strategy {
public:
    OrderBookImbalanceMomentum(StrategyID strategyID, 
                               const std::string& strategyName, 
                               const std::string& groupName);
    ~OrderBookImbalanceMomentum();

public: // Event handlers
    virtual void OnTrade(const TradeDataEventMsg& msg);
    virtual void OnTopQuote(const QuoteEventMsg& msg);
    virtual void OnBar(const BarEventMsg& msg);
    virtual void OnOrderUpdate(const OrderUpdateEventMsg& msg);
    virtual void OnResetStrategyState();
    virtual void OnParamChanged(StrategyParam& param);

private: // Strategy setup
    virtual void RegisterForStrategyEvents(StrategyEventRegister* eventRegister, 
                                          DateType currDate);
    virtual void DefineStrategyParams();
    virtual void DefineStrategyCommands();

private: // Signal generation
    double CalculateOrderBookImbalance(const Instrument* instrument);
    double UpdateAndCalculateSignal(const Instrument* instrument, double imbalance);
    int GenerateSignal(const Instrument* instrument);
    bool IsSignalConfirmed(const Instrument* instrument, int signal);

private: // Risk management
    bool IsSafeToTrade(const Instrument* instrument);
    double CalculateVolatility(const Instrument* instrument);
    int CalculatePositionSize(const Instrument* instrument);
    bool ShouldEmergencyFlatten(const Instrument* instrument);

private: // Trading logic
    void ProcessEntry(const Instrument* instrument, int signal);
    void CheckAndProcessExit(const Instrument* instrument, double current_price);
    bool ShouldExit(const Instrument* instrument, double current_price);

private: // Order management
    void SendMarketOrder(const Instrument* instrument, bool is_buy, int quantity);
    void SendLimitOrder(const Instrument* instrument, bool is_buy, 
                       int quantity, double price);
    void CancelAllOrders(const Instrument* instrument);
    void EmergencyFlatten(const Instrument* instrument);

private: // Utility functions
    void LogDebug(const std::string& message);
    TimeType GetCurrentTime() const { return current_strategy_time_; }

private: // Strategy parameters
    // Signal generation parameters
    int book_depth_;
    int imbalance_window_;
    double signal_threshold_;
    int confirmation_ticks_;
    double min_volatility_;
    
    // Execution parameters
    double target_ticks_;
    double max_loss_ticks_;
    int max_hold_seconds_;
    
    // Risk management parameters
    int max_position_;
    double account_risk_per_trade_;
    double max_daily_loss_;
    double max_spread_ticks_;
    int max_consecutive_losses_;
    
    // Debug
    bool debug_;

private: // Strategy state
    std::unordered_map<const Instrument*, InstrumentState> instrument_states_;
    TimeType current_strategy_time_;
};

extern "C" {
    _STRATEGY_EXPORTS const char* GetType() { 
        return "OrderBookImbalanceMomentum"; 
    }
    
    _STRATEGY_EXPORTS IStrategy* CreateStrategy(const char* strategyType, 
                                              unsigned strategyID, 
                                              const char* strategyName,
                                              const char* groupName) {
        if (strcmp(strategyType, GetType()) == 0) {
            return *(new OrderBookImbalanceMomentum(strategyID, strategyName, groupName));
        }
        return nullptr;
    }
}

#endif

