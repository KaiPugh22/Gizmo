#pragma once
#include <stdio.h>
#define LOG(fmt, ...) printf("  log: " fmt "\n", ##__VA_ARGS__)
