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
    std::vector<Cabinas::Curb::SurveyPoint> Profile;
    for (const FVector2D& Sample : GradeProfileCm)
        Profile.push_back({Sample.X, Sample.Y});
    const auto Heights = Cabinas::Curb::Elevations(LengthCm, *Stations, Profile);
    if (!Heights) {
        UE_LOG(LogTemp, Warning, TEXT("Invalid curb elevation profile on %s"), *GetName());
        return;
    }
    TArray<FTransform> Local;
    Local.Reserve(static_cast<int32>(Stations->size()));
    for (std::size_t Index = 0; Index < Stations->size(); ++Index)
        Local.Emplace(FVector((*Stations)[Index], 0.0, (*Heights)[Index] - Box.Min.Z));
    if (!Local.IsEmpty()) Posts->AddInstances(Local, false, false, false);
}
