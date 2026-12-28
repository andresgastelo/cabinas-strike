#include "SanMiguelCurb.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "CurbLayout.h"

ASanMiguelCurb::ASanMiguelCurb()
{
    PrimaryActorTick.bCanEverTick = false;
    Posts = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Posts"));
    SetRootComponent(Posts);
    Posts->SetMobility(EComponentMobility::Static);
    Posts->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Posts->SetCanEverAffectNavigation(false);
}

void ASanMiguelCurb::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    Posts->ClearInstances();
    const UStaticMesh* Mesh = Posts->GetStaticMesh();
    if (!Mesh || LengthCm == 0) return;
    const FBox Box = Mesh->GetBoundingBox();
    const double Radius = FMath::Max(FMath::Abs(Box.Min.X), FMath::Abs(Box.Max.X));
    std::vector<Cabinas::Curb::Opening> Gaps;
    for (const FVector2D& Range : OpeningsCm) Gaps.push_back({Range.X, Range.Y});
    const auto Stations = Cabinas::Curb::Layout(LengthCm, SpacingCm, Radius,
                                               ClearanceCm, MoveTemp(Gaps));
    if (!Stations) {
        UE_LOG(LogTemp, Warning, TEXT("Invalid curb layout on %s"), *GetName());
        return;
    }
    TArray<FTransform> Local;
    Local.Reserve(static_cast<int32>(Stations->size()));
    for (double X : *Stations)
        Local.Emplace(FVector(X, 0.0, -Box.Min.Z));
    if (!Local.IsEmpty()) Posts->AddInstances(Local, false, false, false);
}
