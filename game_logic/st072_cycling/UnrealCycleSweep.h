#pragma once
#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "SweepLimit.h"

namespace Cabinas::Cycling {
// Straight, constant-grade segment only. EndCenter is the capsule center at
// the usable lane boundary in world centimeters, not an arbitrary lookahead.
inline std::optional<LaneMember> ProbeStraightLane(
    AActor& Owner, const Limits& Lane, Direction Travel, Rider Current,
    FVector StartCenter, FVector EndCenter, float RadiusCm, float HalfHeightCm,
    double BufferMeters, ECollisionChannel Channel,
    std::optional<double> StepSeconds = std::nullopt) {
    if (!IsInGameThread()) return std::nullopt;
    UWorld* World = Owner.GetWorld();
    if (!World || !Owner.HasAuthority() ||
        StartCenter.ContainsNaN() || EndCenter.ContainsNaN() ||
        !FMath::IsFinite(RadiusCm) || !FMath::IsFinite(HalfHeightCm) ||
        RadiusCm <= 0 || HalfHeightCm < RadiusCm || Channel >= ECC_MAX)
        return std::nullopt;
    const auto Clear = FromSweep(Lane,Travel,Current,SweepState::Clear,1,BufferMeters);
    if (!Clear) return std::nullopt;
    const double End = Travel == Direction::Increasing ? Lane.end : Lane.start;
    const double ExpectedCm = 100.0 * FMath::Abs(End-Current.station);
    const double SpanCm = FVector::Dist2D(StartCenter,EndCenter);
    if (FMath::Abs(SpanCm-ExpectedCm) > 1.0 || (ExpectedCm > 0 && SpanCm == 0))
        return std::nullopt;
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(&Owner);
    Params.bFindInitialOverlaps = true;
    const FCollisionShape Shape = FCollisionShape::MakeCapsule(RadiusCm,HalfHeightCm);
    if (StepSeconds && (!FMath::IsFinite(*StepSeconds) || *StepSeconds <= 0))
        return std::nullopt;
    if (ExpectedCm == 0) {
        if (World->OverlapBlockingTestByChannel(StartCenter,FQuat::Identity,Channel,Shape,Params))
            return std::nullopt;
        return Clear;
    }
    double Fraction = 1.0;
    if (StepSeconds) {
        const auto Required = ProbeFraction(Lane,Travel,Current,*StepSeconds,BufferMeters);
        if (!Required) return std::nullopt;
        Fraction = *Required;
    }
    const FVector ProbeEnd = StartCenter + (EndCenter-StartCenter)*Fraction;
    FHitResult Hit;
    if (!World->SweepSingleByChannel(Hit,StartCenter,ProbeEnd,FQuat::Identity,
                                    Channel,Shape,Params)) return Clear;
    if (Hit.bStartPenetrating) return std::nullopt;
    return FromSweep(Lane,Travel,Current,SweepState::Hit,Hit.Time*Fraction,BufferMeters);
}
}
