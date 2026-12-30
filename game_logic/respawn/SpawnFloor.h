#pragma once
#include "SpawnSpace.h"

namespace Cabinas {
struct FloorLimits {
    double maxDropCm, maxReliefCm, minNormalZ, supportFraction;
    bool Valid() const {
        return std::isfinite(maxDropCm) && maxDropCm>0 &&
            std::isfinite(maxReliefCm) && maxReliefCm>=0 &&
            minNormalZ>0 && minNormalZ<=1 && supportFraction>0 && supportFraction<=1;
    }
};
struct GroundHit {
    double height, normalZ;
};

// Trace receives world X, Y, start Z and end Z. Missing or penetrating hits fail.
template<class Trace>
bool Supported(const SpawnVolume& v, FloorLimits limits, Trace trace) {
    if (!v.Valid() || !limits.Valid()) return false;
    const double bottom=v.z-v.halfHeight;
    const double reach=v.radius*limits.supportFraction;
    const double end=bottom-limits.maxDropCm;
    const double start=bottom+v.radius;
    if (!std::isfinite(start) || !std::isfinite(end) || !(start>bottom && bottom>end))
        return false;
    double low=start, high=end;
    constexpr double d=0.7071067811865475;
    constexpr double offsets[][2]={{0,0},{1,0},{-1,0},{0,1},{0,-1},
                                   {d,d},{-d,d},{d,-d},{-d,-d}};
    for (const auto& offset:offsets) {
        const double x=v.x+offset[0]*reach, y=v.y+offset[1]*reach;
        if (!std::isfinite(x) || !std::isfinite(y)) return false;
        const auto hit=trace(x,y,start,end);
        if (!hit || !std::isfinite(hit->height) || hit->height<end || hit->height>start ||
            !(hit->normalZ>=limits.minNormalZ && hit->normalZ<=1)) return false;
        if (offset[0]==0 && offset[1]==0 && hit->height>bottom) return false;
        low=(std::min)(low,hit->height);
        high=(std::max)(high,hit->height);
        if (high-low>limits.maxReliefCm) return false;
    }
    return true;
}
}
