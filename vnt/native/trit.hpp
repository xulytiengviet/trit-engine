#pragma once
#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
namespace vnt {
inline int64_t dot(std::span<const int8_t> w,std::span<const int8_t> x){
 if(w.size()!=x.size()||w.size()>static_cast<size_t>(INT32_MAX))throw std::invalid_argument("shape");
 int64_t s=0;for(size_t i=0;i<w.size();++i){if(w[i]==1)s+=x[i];else if(w[i]==-1)s-=x[i];else if(w[i]!=0)throw std::invalid_argument("trit");}return s;
}
}
