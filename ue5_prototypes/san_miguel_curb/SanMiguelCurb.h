#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SanMiguelCurb.generated.h"

class UInstancedStaticMeshComponent;

UCLASS()
class ASanMiguelCurb : public AActor
{
    GENERATED_BODY()
public:
    ASanMiguelCurb();
    virtual void OnConstruction(const FTransform& Transform) override;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Curb")
    TObjectPtr<UInstancedStaticMeshComponent> Posts;

    UPROPERTY(EditAnywhere, Category="Curb", meta=(ClampMin="0"))
    double LengthCm = 0;

    UPROPERTY(EditAnywhere, Category="Curb", meta=(ClampMin="1"))
    double SpacingCm = 175;

    UPROPERTY(EditAnywhere, Category="Curb", meta=(ClampMin="0"))
    double ClearanceCm = 30;

    // X and Y are start and end distances along local +X in centimeters.
    UPROPERTY(EditAnywhere, Category="Curb")
    TArray<FVector2D> OpeningsCm;

    // Optional (horizontal station, local elevation) samples in centimeters.
    UPROPERTY(EditAnywhere, Category="Curb")
    TArray<FVector2D> GradeProfileCm;
};
