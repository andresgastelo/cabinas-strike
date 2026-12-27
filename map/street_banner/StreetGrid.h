#pragma once
#include "StreetBanner.h"
#include <algorithm>
#include <array>
#include <vector>

namespace Cabinas {
// Build once per immutable street snapshot. Map coordinates in centimeters.
class StreetGrid {
    static constexpr int Side = 32;
    static constexpr double Cell = 10000.0;
    static constexpr double Half = Cell * Side / 2;
    std::array<std::vector<Centerline>, Side*Side> cells_;
    std::vector<Centerline> all_;

    static double Distance(StreetPoint p, const Centerline& s) {
        const double dx=s.b.x-s.a.x, dy=s.b.y-s.a.y;
        const double x=p.x-s.a.x, y=p.y-s.a.y;
        const double t=std::clamp((x*dx+y*dy)/(dx*dx+dy*dy),0.0,1.0);
        return std::hypot(x-t*dx,y-t*dy);
    }

public:
    explicit StreetGrid(const std::vector<Centerline>& lines) {
        for (const auto& s : lines) {
            if (s.id<1 || s.id>174) continue;
            const double dx=s.b.x-s.a.x, dy=s.b.y-s.a.y;
            if (dx*dx+dy*dy>0 && std::isfinite(dx*dx+dy*dy)) all_.push_back(s);
        }
        std::vector<double> distances(all_.size());
        for (int i=0;i<Side*Side && !all_.empty();++i) {
            StreetPoint center{(i%Side+0.5)*Cell-Half,(i/Side+0.5)*Cell-Half};
            for (std::size_t j=0;j<all_.size();++j)
                distances[j]=Distance(center,all_[j]);
            // Distance to any segment changes by at most the cell half-diagonal.
            // Keep a full diagonal plus the banner's 300 cm switch margin.
            const double limit=*std::min_element(distances.begin(),distances.end())
                               + std::sqrt(2.0)*Cell + 301.0;
            for (std::size_t j=0;j<all_.size();++j)
                if (distances[j]<=limit) cells_[i].push_back(all_[j]);
        }
    }

    const std::vector<Centerline>& Candidates(StreetPoint p) const {
        if (!(std::abs(p.x)<Half && std::abs(p.y)<Half)) return all_;
        const int col=(std::min)(Side-1,static_cast<int>((p.x+Half)/Cell));
        const int row=(std::min)(Side-1,static_cast<int>((p.y+Half)/Cell));
        return cells_[row*Side+col];
    }

    int Lookup(StreetPoint p, int current) const {
        const auto& nearby=Candidates(p);
        return StreetBanner(p,nearby.data(),nearby.size(),current);
    }
};
}
