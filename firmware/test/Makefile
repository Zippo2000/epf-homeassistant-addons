# Host-side contract tests for the frame parser (no Arduino toolchain needed).
CXX ?= g++
CXXFLAGS ?= -std=c++17 -Wall -Wextra -Werror -O2

all: test_frame_parser contract_check

test_frame_parser: test_frame_parser.cpp ../src/frame_parser.h
	$(CXX) $(CXXFLAGS) -o $@ test_frame_parser.cpp

contract_check: contract_check.cpp ../src/frame_parser.h
	$(CXX) $(CXXFLAGS) -o $@ contract_check.cpp

test: test_frame_parser
	./test_frame_parser

clean:
	rm -f test_frame_parser contract_check

.PHONY: all test clean