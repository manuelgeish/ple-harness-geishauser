
import sys
import ifcopenshell
import ifcopenshell.util.element
import numpy as np

# Output path for the IFC model
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "/app/files/dc_model__hall_seed005_d100__mep_routing/output/model.ifc"

# Constants based on drawing interpretation and task description
# All units are in millimeters, but ifcopenshell placement translations are in meters
MM_TO_M = 0.001

# Helper function to create a local placement
def create_local_placement(relative_to, translation_mm=(0,0,0), axis=None):
    if axis is None:
        axis = factory.createIfcAxis2Placement3D(
            factory.createIfcCartesianPoint((0.0, 0.0, 0.0)),
            factory.createIfcDirection((0.0, 0.0, 1.0)),
            factory.createIfcDirection((1.0, 0.0, 0.0))
        )
    return factory.createIfcLocalPlacement(
        relative_to,
        axis,
        factory.createIfcCartesianPoint((translation_mm[0] * MM_TO_M, translation_mm[1] * MM_TO_M, translation_mm[2] * MM_TO_M))
    )

# Create a new IFC file
factory = ifcopenshell.template.ifc4.create(schema_identifier="IFC4")

# Project setup
project = factory.createIfcProject(
    ifcopenshell.util.element.get_guid(),
    OwnerHistory=factory.createIfcOwnerHistory(),
    Name="Data Hall MEP Routing",
    RepresentationContexts=[
        factory.createIfcGeometricRepresentationContext(
            ContextType="Model",
            CoordinateSpaceDimension=3,
            Precision=1.0E-5,
            WorldCoordinateSystem=factory.createIfcAxis2Placement3D(factory.createIfcCartesianPoint((0.0, 0.0, 0.0))),
            TrueNorth=factory.createIfcDirection((0.0, 1.0, 0.0))
        ),
        factory.createIfcGeometricRepresentationContext(
            ContextType="Plan",
            CoordinateSpaceDimension=2,
            Precision=1.0E-5,
            WorldCoordinateSystem=factory.createIfcAxis2Placement2D(factory.createIfcCartesianPoint((0.0, 0.0)))
        )
    ],
    UnitsInContext=factory.createIfcUnitAssignment(
        [
            factory.createIfcSIUnit(
                UnitType="LENGTHUNIT",
                Name="MILLI",
                Prefix="MILLI",
                Measures="METRE"
            )
        ]
    )
)

# Site and Building
site_placement = create_local_placement(None)
site = factory.createIfcSite(ifcopenshell.util.element.get_guid(), OwnerHistory=factory.createIfcOwnerHistory(), Name="Data Center Site", ObjectPlacement=site_placement)

building_placement = create_local_placement(site_placement)
building = factory.createIfcBuilding(ifcopenshell.util.element.get_guid(), OwnerHistory=factory.createIfcOwnerHistory(), Name="Data Hall Building", ObjectPlacement=building_placement)

factory.createIfcRelAggregates(ifcopenshell.util.element.get_guid(), OwnerHistory=factory.createIfcOwnerHistory(), RelatingObject=site, RelatedObjects=[building])
factory.createIfcRelAggregates(ifcopenshell.util.element.get_guid(), OwnerHistory=factory.createIfcOwnerHistory(), RelatingObject=project, RelatedObjects=[site])

# Building Storey (Data Hall Floor)
storey_placement = create_local_placement(building_placement, translation_mm=(0,0,0))
storey = factory.createIfcBuildingStorey(ifcopenshell.util.element.get_guid(), OwnerHistory=factory.createIfcOwnerHistory(), Name="Data Hall Floor", ObjectPlacement=storey_placement)
factory.createIfcRelAggregates(ifcopenshell.util.element.get_guid(), OwnerHistory=factory.createIfcOwnerHistory(), RelatingObject=building, RelatedObjects=[storey])

# Write the IFC file
factory.write(OUT_PATH)

print(f"IFC model with basic spatial structure written to {OUT_PATH}")
