"""Render OVITO-classified XYZ snapshots with Blender Cycles."""
import argparse
from itertools import combinations, product
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector


def material(name, rgb):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*rgb, 1.0)
    result.use_nodes = True
    surface = result.node_tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (*rgb, 1.0)
    surface.inputs["Roughness"].default_value = 0.46
    return result


def linear(value):
    unit = float(value)
    return unit / 12.92 if unit <= 0.04045 else ((unit + 0.055) / 1.055) ** 2.4


def spheres(name, coordinates, color, radius):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coordinates, [], [])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    nodes = bpy.data.node_groups.new(name + " instances", "GeometryNodeTree")
    nodes.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nodes.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    modifier = obj.modifiers.new("Atomic spheres", "NODES")
    modifier.node_group = nodes
    source = nodes.nodes.new("NodeGroupInput")
    primitive = nodes.nodes.new("GeometryNodeMeshIcoSphere")
    primitive.inputs["Radius"].default_value = radius
    primitive.inputs["Subdivisions"].default_value = 2
    smooth = nodes.nodes.new("GeometryNodeSetShadeSmooth")
    shade = nodes.nodes.new("GeometryNodeSetMaterial")
    shade.inputs["Material"].default_value = material(name, color)
    instance = nodes.nodes.new("GeometryNodeInstanceOnPoints")
    output = nodes.nodes.new("NodeGroupOutput")
    nodes.links.new(primitive.outputs["Mesh"], smooth.inputs["Geometry"])
    nodes.links.new(smooth.outputs["Geometry"], shade.inputs["Geometry"])
    nodes.links.new(shade.outputs["Geometry"], instance.inputs["Instance"])
    nodes.links.new(source.outputs["Geometry"], instance.inputs["Points"])
    nodes.links.new(instance.outputs["Instances"], output.inputs["Geometry"])


def box_edges(lattice):
    curves = bpy.data.curves.new("Periodic simulation cell", "CURVE")
    curves.dimensions = "3D"
    curves.bevel_depth = 0.11
    corners = list(product((-.5, .5), repeat=3))
    for first, second in combinations(corners, 2):
        if sum(a != b for a, b in zip(first, second)) != 1:
            continue
        edge = curves.splines.new("POLY")
        edge.points.add(1)
        for point, corner in zip(edge.points, (first, second)):
            xyz = sum((direction * edge_vector for direction, edge_vector in zip(corner, lattice)), Vector())
            point.co = (*xyz, 1)
    obj = bpy.data.objects.new(curves.name, curves)
    bpy.context.collection.objects.link(obj)
    curves.materials.append(material("Cell edges", (.11, .15, .21)))


def aim(obj, xyz):
    obj.rotation_euler = (Vector(xyz) - obj.location).to_track_quat("-Z", "Y").to_euler()


def draw(path, destination):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with path.open() as stream:
        count = int(next(stream))
        header = next(stream)
        lattice_flat = [float(v) for v in re.search(r'Lattice="([^"]+)"', header)[1].split()]
        lattice = [Vector(lattice_flat[i:i+3]) for i in (0, 3, 6)]
        origin = Vector([float(v) for v in re.search(r'Origin="([^"]+)"', header)[1].split()])
        center = origin + sum(lattice, Vector()) / 2
        species = {}
        palette = {}
        for row in stream:
            name, x, y, z, red, green, blue = row.split()
            palette.setdefault(name, (red, green, blue))
            species.setdefault(name, []).append(Vector((float(x), float(y), float(z))) - center)
        assert sum(map(len, species.values())) == count
    for name, points in species.items():
        hue = tuple(linear(component) for component in palette[name])
        spheres(name, points, hue, 0.93)
    box_edges(lattice)

    bpy.ops.object.camera_add(location=(105, -150, 91))
    camera = bpy.context.object
    aim(camera, (0, 0, 0))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 110
    scene = bpy.context.scene
    scene.camera = camera
    for pos, power, size in (((-65, -65, 108), 235000, 91), ((80, -25, 49), 95000, 75),
                             ((14, 82, 88), 130000, 82)):
        bpy.ops.object.light_add(type="AREA", location=pos)
        obj = bpy.context.object
        obj.data.energy = power
        obj.data.shape = "DISK"
        obj.data.size = size
        aim(obj, (0, 0, 0))
    scene.world = bpy.data.worlds.new("Neutral fill")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.50
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    bpy.context.view_layer.cycles.use_denoising = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 660
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.use_nodes = True
    compositor = scene.node_tree
    layers = compositor.nodes.get("Render Layers")
    composite = compositor.nodes.get("Composite")
    background = compositor.nodes.new("CompositorNodeAlphaOver")
    background.inputs[1].default_value = (1, 1, 1, 1)
    compositor.links.new(layers.outputs["Image"], background.inputs[2])
    compositor.links.new(background.outputs["Image"], composite.inputs["Image"])
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(destination.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--match", default="r*.xyz")
    parser.add_argument("--phases-only", action="store_true", help="Skip the Cu/Ni composition views.")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.destination.mkdir(parents=True, exist_ok=True)
    for snapshot in sorted(args.source.glob(args.match)):
        if not (args.phases_only and snapshot.stem.endswith("-model")):
            draw(snapshot, args.destination / (snapshot.stem + ".png"))
