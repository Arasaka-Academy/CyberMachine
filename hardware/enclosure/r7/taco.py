"""[INPUT]: 原厂 Taco V1.61 STEP、R6 定位坐标及 R7 壳壁位置。
[OUTPUT]: 主板实体、原厂固定孔复核和七组 I/O 开孔量规。
[POS]: 以同一位移连接主板、SATA 接头、铜柱和外壳接口。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

from pathlib import Path

import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon,
                               BRepBuilderAPI_Transform)
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec


TACO_STEP = (Path(__file__).resolve().parents[3] / 'references' / 'radxa-taco'
             / 'radxa_taco_3d_stp_v1.61.stp')
NATIVE_PLACEMENT = (-6.0, 42.0, 21.0)
BOARD_HOLES = ((-53.35, 38.9), (-38.9, -17.8), (46.0, -17.8), (53.2, 38.95))
PCB_UNDERSIDE = 21.0
PCB_THICKNESS = 1.6
SATA_Z = 33.2996841168
SATA_X = (-48.9, -27.4, -5.9, 15.6, 37.1)
USBC_SHELL_BOUNDS = ((-37.67591344, -43.65, 11.93), (-33.99591334, -29.65, 22.9))

# 端面来自原厂 STEP。宽高包括插头或按压工具的名义余量。
PORTS = (
    ('DC', -46.415, 15.65, 10.8, 10.8, None, -43.65),
    ('USB-C', -35.835913, 16.4, 7.0, 13.0, 1.8, -43.65),
    ('SW2', -26.54955, 17.5, 5.4, 5.4, None, -44.55993),
    ('HDMI', -12.02201, 18.15, 17.4, 10.2, 1.6, -44.6),
    ('USB-A', 7.225, 12.61, 17.2, 18.2, 1.2, -45.0),
    ('2.5GbE', 26.335, 14.30, 18.0, 15.5, 1.2, -44.95),
    ('1GbE', 47.335, 14.30, 18.0, 15.5, 1.2, -44.95),
)


def bounds(shape):
    envelope = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, envelope, False, False)
    return np.array([envelope.CornerMin().Coord(), envelope.CornerMax().Coord()])


def board_geometry(offset=(0.0, 0.0, 0.0)):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(TACO_STEP)) == IFSelect_RetDone
    assert reader.TransferRoots() == 1
    transform = gp_Trsf()
    transform.SetTranslationPart(gp_Vec(*(base + add for base, add in zip(NATIVE_PLACEMENT, offset))))
    board = BRepBuilderAPI_Transform(reader.OneShape(), transform, True).Shape()
    solids = []
    explorer = TopExp_Explorer(board, TopAbs_SOLID)
    while explorer.More():
        solids.append(TopoDS.Solid(explorer.Current()))
        explorer.Next()
    assert len(solids) == 730

    # 竖向 USB-C 是独立开放壳。保留原厂形状和面向。
    usb_c = []
    explorer = TopExp_Explorer(board, TopAbs_SHELL, TopAbs_SOLID)
    while explorer.More():
        shell = TopoDS.Shell(explorer.Current())
        if np.allclose(bounds(shell), np.array(USBC_SHELL_BOUNDS) + offset, atol=1e-5, rtol=0):
            usb_c.append(shell)
        explorer.Next()
    assert len(usb_c) == 1
    return board, solids, usb_c[0]


def verify_board_coordinates(solids, offset=(0.0, 0.0, 0.0)):
    dx, dy, dz = offset
    holes = set()
    explorer = TopExp_Explorer(solids[0], TopAbs_FACE)
    while explorer.More():
        surface = BRepAdaptor_Surface(TopoDS.Face(explorer.Current()))
        if surface.GetType() == GeomAbs_Cylinder:
            cylinder = surface.Cylinder()
            center = cylinder.Location()
            low, high = bounds(explorer.Current())
            if (abs(cylinder.Radius() - 1.35) < 1e-6
                    and abs(cylinder.Axis().Direction().Z()) > 0.999
                    and abs(low[2] - PCB_UNDERSIDE - dz) < 1e-6
                    and abs(high[2] - PCB_UNDERSIDE - PCB_THICKNESS - dz) < 1e-6):
                holes.add((round(center.X() - dx, 4), round(center.Y() - dy, 4)))
        explorer.Next()
    assert set(BOARD_HOLES) <= holes, sorted(holes)
    for index, x in zip(range(695, 690, -1), SATA_X):
        connector = bounds(solids[index])
        assert abs(connector[:, 0].mean() - x - dx) < 0.01
        assert abs(connector[1, 2] - SATA_Z - dz) < 1e-5
    all_bounds = np.array([bounds(solid) for solid in solids])
    envelope = (all_bounds[:, 0, :].min(axis=0), all_bounds[:, 1, :].max(axis=0))
    return {
        'native_solids': len(solids),
        'native_envelope_mm': np.round(envelope, 4).tolist(),
        'standoff_centers_mm': [(x + dx, y + dy) for x, y in BOARD_HOLES],
        'standoff_hole_mm': 2.7,
        'sata_centers_x_mm': [x + dx for x in SATA_X],
        'sata_top_z_mm': SATA_Z + dz,
    }


def io_tools(io_outer_y, io_inner_y, offset=(0.0, 0.0, 0.0)):
    dx, _, dz = offset
    assert io_outer_y < io_inner_y
    start = io_outer_y - 0.1
    end = io_inner_y + 0.1
    return [_port_tool(x + dx, z + dz, width, height, chamfer, start, end)
            for _, x, z, width, height, chamfer, _ in PORTS]


def io_gauges(io_outer_y, offset=(0.0, 0.0, 0.0)):
    dx, dy, dz = offset
    return [(name, _port_tool(x + dx, z + dz, width - 0.8, height - 0.8, chamfer,
                             io_outer_y - 15, face + dy))
            for name, x, z, width, height, chamfer, face in PORTS]


def _port_tool(x, z, width, height, chamfer, start, end):
    if chamfer is None:
        axis = gp_Ax2(gp_Pnt(x, start, z), gp_Dir(0, 1, 0))
        return BRepPrimAPI_MakeCylinder(axis, width / 2, end - start).Shape()
    left, right = x - width / 2, x + width / 2
    low, high = z - height / 2, z + height / 2
    points = ((left + chamfer, low), (right - chamfer, low), (right, low + chamfer),
              (right, high - chamfer), (right - chamfer, high), (left + chamfer, high),
              (left, high - chamfer), (left, low + chamfer))
    wire = BRepBuilderAPI_MakePolygon()
    for px, pz in points:
        wire.Add(gp_Pnt(px, start, pz))
    wire.Close()
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, end - start, 0)).Shape()
