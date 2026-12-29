#pragma once
#include <algorithm>
#include <cmath>
#include <optional>

namespace Cabinas::Cycling {

// Survey stations increase eastward. Supply direction from verified lane data.
enum class Direction { Increasing, Decreasing };
struct Rider { double station, speed; };
struct Limits {
    double start, end; // Usable center stations after end clearances.
    double cruise, acceleration, braking, separation;
};
struct Movement {
    Rider next;
    bool atBoundary;
    bool emergencyStop;
};

// SI units. A leader is the nearest rider ahead in this same directed lane.
// Use a common pre-step snapshot so iteration order cannot change the outcome.
inline std::optional<Movement> Advance(const Limits& lane, Direction direction,
    Rider rider, double dt, std::optional<double> leader = std::nullopt) {
    constexpr double markedEnd = 120.0;
    for (double value : {lane.start, lane.end, lane.cruise, lane.acceleration,
                         lane.braking, lane.separation, rider.station, rider.speed, dt})
        if (!std::isfinite(value)) return std::nullopt;
    if (lane.start < 0 || lane.end > markedEnd || lane.end <= lane.start ||
        lane.cruise <= 0 || lane.acceleration <= 0 || lane.braking <= 0 ||
        lane.separation <= 0 || rider.station < lane.start || rider.station > lane.end ||
        rider.speed < 0 || dt <= 0 ||
        (direction != Direction::Increasing && direction != Direction::Decreasing))
        return std::nullopt;
    const double sign = direction == Direction::Increasing ? 1 : -1;
    const double end = sign > 0 ? lane.end : lane.start;
    double stop = end;
    if (leader) {
        if (!std::isfinite(*leader) || *leader < lane.start || *leader > lane.end)
            return std::nullopt;
        stop = *leader - sign*lane.separation;
        if (sign*(stop-rider.station) < 0) return std::nullopt;
    }
    const double room = sign*(stop-rider.station);
    const double v = rider.speed;
    const double brakeDistance = v*v/(2*lane.braking);
    if (!std::isfinite(brakeDistance)) return std::nullopt;
    // A newly observed obstacle can be inside normal braking distance.
    if (brakeDistance > room + 1e-9)
        return Movement{{rider.station,0},rider.station==end,true};
    if (room <= 1e-9) return Movement{{stop,0},stop==end,false};

    // Accelerate to the feasible peak, cruise, then brake to zero at stop.
    // If already over cruise, brake to cruise before the constant-speed phase.
    const double a = lane.acceleration, b = lane.braking;
    const double peak = (std::min)(lane.cruise,
        std::sqrt((2*a*room + v*v)/(1+a/b)));
    if (!std::isfinite(peak) || peak <= 0) return std::nullopt;
    const double rate = peak >= v ? a : -b;
    const double ramp = (peak-v)/rate;
    const double rampDistance = (v+peak)*ramp/2;
    const double cruise = (std::max)(0.0, (room-rampDistance-peak*peak/(2*b))/peak);
    if (!std::isfinite(ramp) || !std::isfinite(cruise)) return std::nullopt;
    double distance, speed;
    if (dt < ramp) {
        speed = v+rate*dt;
        distance = (v+speed)*dt/2;
    } else if (dt < ramp+cruise) {
        speed = peak;
        distance = rampDistance+(dt-ramp)*peak;
    } else {
        speed = peak-b*(dt-ramp-cruise);
        if (speed <= 0) return Movement{{stop,0},stop==end,false};
        distance = room-speed*speed/(2*b);
    }
    if (!std::isfinite(distance) || !std::isfinite(speed)) return std::nullopt;
    const double x = std::clamp(rider.station+sign*distance,lane.start,lane.end);
    const double bounded = sign*(x-stop) >= 0 ? stop : x;
    return Movement{{bounded,bounded==stop ? 0 : speed},bounded==end,false};
}
}
