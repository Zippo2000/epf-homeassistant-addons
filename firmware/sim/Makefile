# Host build of the firmware "digital twin" simulation.
# Compiles the REAL sketch + panel driver against the mock Arduino layer.
CXX ?= g++
CXXFLAGS ?= -std=c++17 -O1 -g -Wall -Wno-unused-variable -Wno-unused-but-set-variable \
            -Iarduino -I..
LDLIBS ?= -pthread

SIM = sim
SRC = sim_main.cpp arduino/Arduino.cpp ../epd7in3e.cpp ../epdif.cpp

all: $(SIM)

$(SIM): $(SRC) $(wildcard arduino/*.h arduino/driver/*.h) ../epd7in3e.ino ../src/frame_parser.h
	$(CXX) $(CXXFLAGS) -o $(SIM) $(SRC) $(LDLIBS)

test: $(SIM)
	./$(SIM)

clean:
	rm -f $(SIM)

.PHONY: all test clean
