#pragma once
#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "SpawnFloor.h"

namespace Cabinas {
// Probe the exact center that will be reserved. The server supplies bounds
// and a floor trace channel that ignores pawns and temporary props.
inline SpawnCandidate ProbeSpawn(AActor& Authority, const SpawnVolume& Volume,
    double DeathDistanceCm, bool InBounds, FloorLimits Limits,
    ECollisionChannel FloorChannel, FName PawnProfile) {
    const SpawnCandidate Rejected{DeathDistanceCm,false,false,InBounds};
    if (!IsInGameThread() || !Authority.HasAuthority() || !InBounds ||
        !Volume.Valid() || !Limits.Valid() || FloorChannel>=ECC_MAX ||
        PawnProfile.IsNone() || !FMath::IsFinite(DeathDistanceCm) || DeathDistanceCm<0)
        return Rejected;
    UWorld* World=Authority.GetWorld();
    if (!World || Volume.halfHeight>(std::numeric_limits<float>::max)()) return Rejected;
    const FVector Center(Volume.x,Volume.y,Volume.z);
    const FCollisionShape Capsule=FCollisionShape::MakeCapsule(
        static_cast<float>(Volume.radius),static_cast<float>(Volume.halfHeight));
    if (World->OverlapBlockingTestByProfile(Center,FQuat::Identity,PawnProfile,Capsule))
        return Rejected;
    const auto Trace=[&](double X,double Y,double Start,double End)->std::optional<GroundHit> {
        FHitResult Hit;
        if (!World->LineTraceSingleByChannel(Hit,FVector(X,Y,Start),FVector(X,Y,End),
                                             FloorChannel) || Hit.bStartPenetrating)
            return std::nullopt;
        return GroundHit{Hit.ImpactPoint.Z,Hit.ImpactNormal.Z};
    };
    return {DeathDistanceCm,Supported(Volume,Limits,Trace),true,true};
}
}
