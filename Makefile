CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -I cpp/include -I cpp/include/ninja
SRC := $(wildcard cpp/src/*.cpp) $(wildcard cpp/src/detectors/*.cpp)
BIN := cpp/bin/ninja_core

all: $(BIN)

$(BIN): $(SRC) $(wildcard cpp/include/ninja/*.hpp) $(wildcard cpp/include/ninja/detectors/*.hpp)
	@mkdir -p cpp/bin
	$(CXX) $(CXXFLAGS) -o $@ $(SRC)

clean:
	rm -f $(BIN)

install: all
	@mkdir -p $(HOME)/.local/bin
	cp $(BIN) $(HOME)/.local/bin/ninja_core
	chmod +x $(HOME)/.local/bin/ninja_core
	@echo "Installed ninja_core to ~/.local/bin"

.PHONY: all clean install
