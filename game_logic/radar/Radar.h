#pragma once
#include <cmath>
#include <optional>

namespace Cabinas {

// Normalized screen space: (0,0) center, +X right, +Y down, unit radius.
struct RadarPoint { double x, y; };

struct RadarBlip {
    RadarPoint position;
    bool beyondRange;
};

class Radar {
    double radiusCm_, sine_, cosine_;
    RadarPoint player_;

    Radar(double radius, double radians, bool northUp)
        : radiusCm_(radius),
          sine_(northUp ? 0.0 : std::sin(radians)),
          cosine_(northUp ? 1.0 : std::cos(radians)),
          player_(northUp ? RadarPoint{std::sin(radians), -std::cos(radians)}
                          : RadarPoint{0.0, -1.0}) {}

public:
    // Heading is clockwise from geographic north. Reuse once per HUD frame.
    static std::optional<Radar> Create(double headingDegrees, bool northUp,
                                       double radiusCm = 42000.0) {
        if (!std::isfinite(headingDegrees) || !std::isfinite(radiusCm) || radiusCm <= 0.0)
            return std::nullopt;
        const double angle = std::remainder(headingDegrees, 360.0) *
                             (3.14159265358979323846 / 180.0);
        return Radar(radiusCm, angle, northUp);
    }

    RadarPoint North() const { return {-sine_, -cosine_}; }
    RadarPoint PlayerDirection() const { return player_; }

    // Player-relative offsets in the geographic basis, not raw UE world axes.
    std::optional<RadarBlip> Project(double eastCm, double northCm) const {
        const double distance = std::hypot(eastCm, northCm);
        if (!std::isfinite(distance)) return std::nullopt;
        const bool outside = distance > radiusCm_;
        const double scale = outside ? distance : radiusCm_;
        const double e = eastCm / scale, n = northCm / scale;
        return RadarBlip{{e*cosine_ - n*sine_, -e*sine_ - n*cosine_}, outside};
    }
};
}
