#include "trit.hpp"
#include <array>
#include <cassert>
int main(){std::array<int8_t,3> w{-1,0,1},x{-128,42,127};assert(vnt::dot(w,x)==255);w[0]=2;try{vnt::dot(w,x);return 1;}catch(const std::invalid_argument&){}}
