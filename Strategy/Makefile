# Makefile for OrderBookImbalanceMomentum Strategy

CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -O2 -fPIC -shared

# Strategy Studio Paths (update according to your installation)
SS_DIR = /path/to/strategy_studio
SS_INCLUDE = $(SS_DIR)/includes
SS_LIB = $(SS_DIR)/libs

INCLUDES = -I$(SS_INCLUDE) -I$(SS_INCLUDE)/MarketModels -I$(SS_INCLUDE)/Utilities -I.
LDFLAGS = -L$(SS_LIB)
LIBS = -lStrategyStudio -lboost_date_time -lboost_system -lpthread

TARGET = OrderBookImbalanceMomentum.so
SOURCES = OrderBookImbalanceMomentum.cpp
OBJECTS = $(SOURCES:.cpp=.o)
HEADERS = OrderBookImbalanceMomentum.h

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(OBJECTS)
	@echo "Linking $(TARGET)..."
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -o $@ $^ $(LIBS)
	@echo "Build complete: $(TARGET)"

%.o: %.cpp $(HEADERS)
	@echo "Compiling $<..."
	$(CXX) $(CXXFLAGS) $(INCLUDES) -c $< -o $@

clean:
	@echo "Cleaning build artifacts..."
	rm -f $(OBJECTS) $(TARGET)
	@echo "Clean complete"

help:
	@echo "Available targets:"
	@echo "  all    : Build the strategy library (default)"
	@echo "  clean  : Remove build artifacts"
	@echo "  help   : Show this help message"

