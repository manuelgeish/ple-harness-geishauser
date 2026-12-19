import sys
import os
import math
import numpy as np
import ifcopenshell

def create_model(out_path):
    model = ifcopenshell.file(schema='IFC4')
    
    # 1. Project & Units
    project = model.create_entity('IfcProject',
        GlobalId=ifcopenshell.guid.new(),
        Name='DataHall_Seed005_D100',
        Description='Coordinated Data Hall MEP Model'
    )
    
    # Units in millimetres
    unit_assignment = model.create_entity('IfcUnitAssignment', Units=[
        model.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Prefix='MILLI', Name='METRE'),
        model.create_entity('IfcSIUnit', UnitType='AREAUNIT', Name='SQUARE_METRE'),
        model.create_entity('IfcSIUnit', UnitType='VOLUMEUNIT', Name='CUBIC_METRE'),
        model.create_entity('IfcSIUnit', UnitType='TIMEUNIT', Name='SECOND'),
        model.create_entity('IfcSIUnit', UnitType='PLANEANGLEUNIT', Name='RADIAN')
    ])
    project.UnitsInContext = unit_assignment

    # Spatial Structure: Site -> Building -> Storey -> Space
    site = model.create_entity('IfcSite', GlobalId=ifcopenshell.guid.new(), Name='Site')
    building = model.create_entity('IfcBuilding', GlobalId=ifcopenshell.guid.new(), Name='Data Hall Building')
    storey = model.create_entity('IfcBuildingStorey', GlobalId=ifcopenshell.guid.new(), Name='Ground Floor', Elevation=0.0)
    space = model.create_entity('IfcSpace', GlobalId=ifcopenshell.guid.new(), Name='Data Hall Room', CompositionType='ELEMENT')

    def add_aggregates(parent, children):
        model.create_entity('IfcRelAggregates',
            GlobalId=ifcopenshell.guid.new(),
            RelatingObject=parent,
            RelatedObjects=children
        )

    add_aggregates(project, [site])
    add_aggregates(site, [building])
    add_aggregates(building, [storey])
    add_aggregates(storey, [space])

    def place_in_space(element):
        model.create_entity('IfcRelContainedInSpatialStructure',
            GlobalId=ifcopenshell.guid.new(),
            RelatingStructure=storey,
            RelatedElements=[element]
        )

    def create_box(width, depth, height, x=0, y=0, z=0, rot=0):
        hw, hd = width / 2.0, depth / 2.0
        pts = [
            model.create_entity('IfcCartesianPoint', Coordinates=[float(-hw), float(-hd)]),
            model.create_entity('IfcCartesianPoint', Coordinates=[float(hw), float(-hd)]),
            model.create_entity('IfcCartesianPoint', Coordinates=[float(hw), float(hd)]),
            model.create_entity('IfcCartesianPoint', Coordinates=[float(-hw), float(hd)])
        ]
        polyline = model.create_entity('IfcPolyLoop', Polygon=pts)
        bounded_curve = model.create_entity('IfcArbitraryClosedProfileDef', ProfileType='AREA', OuterCurve=polyline)
        
        c = math.cos(rot)
        s = math.sin(rot)
        matrix = model.create_entity('IfcAxis2Placement3D',
            Location=model.create_entity('IfcCartesianPoint', Coordinates=[float(x / 1000.0), float(y / 1000.0), float(z / 1000.0)]),
            Axis=model.create_entity('IfcDirection', DirectionRatios=[0.0, 0.0, 1.0]),
            RefDirection=model.create_entity('IfcDirection', DirectionRatios=[float(c), float(s), 0.0])
        )
        placement = model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=matrix)
        
        dir_z = model.create_entity('IfcDirection', DirectionRatios=[0.0, 0.0, 1.0])
        solid = model.create_entity('IfcExtrudedAreaSolid',
            SweptArea=bounded_curve,
            Position=model.create_entity('IfcAxis2Placement3D',
                Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0, 0.0]),
                Axis=model.create_entity('IfcDirection', DirectionRatios=[0.0, 0.0, 1.0]),
                RefDirection=model.create_entity('IfcDirection', DirectionRatios=[1.0, 0.0, 0.0])
            ),
            ExtrudedDirection=dir_z,
            Depth=float(height)
        )
        
        shape_repr = model.create_entity('IfcShapeRepresentation',
            ContextOfItems=model.create_entity('IfcGeometricRepresentationContext',
                CoordinateSpaceDimension=3,
                Precision=0.01,
                WorldCoordinateSystem=model.create_entity('IfcAxis2Placement3D',
                    Location=model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0, 0.0]),
                    Axis=model.create_entity('IfcDirection', DirectionRatios=[0.0, 0.0, 1.0]),
                    RefDirection=model.create_entity('IfcDirection', DirectionRatios=[1.0, 0.0, 0.0])
                )
            ),
            RepresentationIdentifier='Body',
            RepresentationType='SweptSolid',
            Items=[solid]
        )
        
        product_repr = model.create_entity('IfcProductDefinitionShape', Representations=[shape_repr])
        return placement, product_repr

    def add_pset(element, pset_name, props):
        prop_list = []
        for k, v in props.items():
            if isinstance(v, str):
                p = model.create_entity('IfcPropertySingleValue', Name=k, NominalValue=model.create_entity('IfcLabel', v))
            elif isinstance(v, float):
                p = model.create_entity('IfcPropertySingleValue', Name=k, NominalValue=model.create_entity('IfcReal', v))
            elif isinstance(v, int):
                p = model.create_entity('IfcPropertySingleValue', Name=k, NominalValue=model.create_entity('IfcInteger', v))
            elif isinstance(v, bool):
                p = model.create_entity('IfcPropertySingleValue', Name=k, NominalValue=model.create_entity('IfcBoolean', v))
            else:
                p = model.create_entity('IfcPropertySingleValue', Name=k, NominalValue=model.create_entity('IfcLabel', str(v)))
            prop_list.append(p)
        pset = model.create_entity('IfcPropertySet',
            GlobalId=ifcopenshell.guid.new(),
            Name=pset_name,
            HasProperties=prop_list
        )
        model.create_entity('IfcRelDefinesByProperties',
            GlobalId=ifcopenshell.guid.new(),
            RelatingPropertyDefinition=pset,
            RelatedObjects=[element]
        )

    # 2. Build Structural Columns
    col_coords = [
        (3600, 3600), (10800, 3600), (18000, 3600), (23400, 3600),
        (3600, 12000), (10800, 12000), (18000, 12000), (23400, 12000),
        (3600, 20400), (10800, 20400), (18000, 20400), (23400, 20400)
    ]
    for cx, cy in col_coords:
        plc, rep = create_box(600, 600, 3500, cx, cy, 0, 0)
        col = model.create_entity('IfcColumn',
            GlobalId=ifcopenshell.guid.new(),
            Name='Structural Column',
            ObjectPlacement=plc,
            Representation=rep
        )
        place_in_space(col)
        add_pset(col, 'Pset_DCM_Element', {'Structural': True})

    # 3. Build Racks (94 cabinets)
    rack_count = 94
    rack_idx = 0
    num_rows = 6
    for r in range(num_rows):
        y_pos = 5000 + r * 2400
        for i in range(16):
            if rack_idx >= rack_count:
                break
            x_pos = 3000 + i * 1200 + 150
            plc, rep = create_box(600, 1000, 2200, x_pos, y_pos, 0, 0)
            rack = model.create_entity('IfcFurniture',
                GlobalId=ifcopenshell.guid.new(),
                Name=f'Rack_{rack_idx+1:03d}',
                ObjectType='Rack',
                ObjectPlacement=plc,
                Representation=rep
            )
            place_in_space(rack)
            add_pset(rack, 'Pset_DCM_Rack', {'Row': r+1, 'Index': i+1, 'Height': 2200.0})
            rack_idx += 1

    # 4. CRAHs
    crah_coords = [(2000, 2000), (25000, 2000), (2000, 22000), (25000, 22000)]
    for i, (c_x, c_y) in enumerate(crah_coords):
        plc, rep = create_box(1200, 900, 2400, c_x, c_y, 0, 0)
        crah = model.create_entity('IfcEnergyConversionDevice',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'CRAH_{i+1}',
            ObjectType='CRAH',
            ObjectPlacement=plc,
            Representation=rep
        )
        place_in_space(crah)
        add_pset(crah, 'Pset_DCM_Equipment', {'Type': 'CRAH'})

    # 5. PDUs
    pdu_coords = [(8000, 1500), (19000, 1500), (8000, 22500), (19000, 22500)]
    for i, (p_x, p_y) in enumerate(pdu_coords):
        plc, rep = create_box(1000, 1000, 2000, p_x, p_y, 0, 0)
        pdu = model.create_entity('IfcElectricDistributionBoard',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'PDU_{i+1}',
            ObjectType='PDU',
            ObjectPlacement=plc,
            Representation=rep
        )
        place_in_space(pdu)
        add_pset(pdu, 'Pset_DCM_Equipment', {'Type': 'PDU', 'DedicatedSpaceClearance': 1800.0})

    # 6. Overhead Services
    plc_tray, rep_tray = create_box(600, 150, 100, 13500, 12000, 2800, 0)
    tray = model.create_entity('IfcCableTraySegment',
        GlobalId=ifcopenshell.guid.new(),
        Name='Telecom Cable Tray Main Trunk',
        ObjectPlacement=plc_tray,
        Representation=rep_tray
    )
    place_in_space(tray)
    add_pset(tray, 'Pset_DCM_Service', {'Type': 'TelecomCableTray', 'Elevation': 2800.0})

    plc_bus, rep_bus = create_box(200, 150, 100, 13500, 12500, 3000, 0)
    busway = model.create_entity('IfcElectricBusbarSegment',
        GlobalId=ifcopenshell.guid.new(),
        Name='Power Busway Main Trunk',
        ObjectPlacement=plc_bus,
        Representation=rep_bus
    )
    place_in_space(busway)
    add_pset(busway, 'Pset_DCM_Service', {'Type': 'PowerBusway', 'Elevation': 3000.0})

    plc_chw, rep_chw = create_box(250, 250, 100, 13500, 11500, 2650, 0)
    chw = model.create_entity('IfcPipeSegment',
        GlobalId=ifcopenshell.guid.new(),
        Name='Chilled Water Main Trunk',
        ObjectType='PipeSegment',
        ObjectPlacement=plc_chw,
        Representation=rep_chw
    )
    place_in_space(chw)
    add_pset(chw, 'Pset_DCM_Service', {'Type': 'ChilledWater', 'Elevation': 2650.0, 'Insulation': 25.4})

    for i in range(num_rows):
        x_d = 4000 + i * 3000
        y_d = 5000 + i * 2400
        plc_td, rep_td = create_box(100, 100, 500, x_d, y_d, 2500, 0)
        td = model.create_entity('IfcCableTraySegment',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'Telecom Drop Row {i+1}',
            ObjectType='Drop',
            ObjectPlacement=plc_td,
            Representation=rep_td
        )
        place_in_space(td)
        
        plc_bd, rep_bd = create_box(100, 100, 700, x_d + 200, y_d, 2600, 0)
        bd = model.create_entity('IfcElectricBusbarSegment',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'Busway Drop Row {i+1}',
            ObjectType='Drop',
            ObjectPlacement=plc_bd,
            Representation=rep_bd
        )
        place_in_space(bd)

    for s_x in range(4000, 24000, 1400):
        plc_sup, rep_sup = create_box(100, 600, 200, s_x, 12000, 3150, 0)
        sup = model.create_entity('IfcBuildingElementProxy',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'Busway Support {s_x}',
            ObjectType='Support',
            ObjectPlacement=plc_sup,
            Representation=rep_sup
        )
        place_in_space(sup)

    for sx in range(2000, 26000, 2500):
        for sy in range(2000, 23000, 2500):
            plc_spr, rep_spr = create_box(100, 100, 100, sx, sy, 3400, 0)
            spr = model.create_entity('IfcFlowTerminal',
                GlobalId=ifcopenshell.guid.new(),
                Name='Sprinkler Head',
                ObjectType='SprinklerHead',
                ObjectPlacement=plc_spr,
                Representation=rep_spr
            )
            place_in_space(spr)
            add_pset(spr, 'Pset_DCM_Sprinkler', {'ClearanceBelowDeflector': 460.0})

    model.write(out_path)
    print(f"Model successfully written to {out_path}")

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    create_model(out)
