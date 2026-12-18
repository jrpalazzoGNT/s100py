""" Functions to create S111 data from other sources

"""
import numpy

import numpy

from ..v2_0 import utils as v2_0_utils
from ..v2_0.utils import add_surface_current_instance, add_data_from_arrays, write_data_file  # noqa: F401 (unchanged)
from .api import S111File, S111Exception, PRODUCT_SPECIFICATION, SurfaceCurrentFeatureInstanceDCF3, axis_names_of

#: S-100 attribute name -> s100py property name
BOUND_PROPERTIES = {
    "westBoundLongitude": "west_bound_longitude",
    "eastBoundLongitude": "east_bound_longitude",
    "southBoundLatitude": "south_bound_latitude",
    "northBoundLatitude": "north_bound_latitude",
}
BOUND_NAMES = tuple(BOUND_PROPERTIES)
GEOGRAPHIC_CRS = 4326


def create_s111(output_file, dcf, speed_uncertainty=False, direction_uncertainty=False) -> S111File:
    """ Same as the 2.0 create_s111 but returns an Edition 2.1 S111File. """
    data_file = output_file if isinstance(output_file, S111File) else S111File(output_file, "w")
    return v2_0_utils.create_s111(data_file, dcf, speed_uncertainty, direction_uncertainty)


def add_metadata(metadata: dict, data_file) -> S111File:
    """ Same as the 2.0 add_metadata but stamps the Edition 2.1 productSpecification. """
    v2_0_utils.add_metadata(metadata, data_file)
    data_file.root.product_specification = PRODUCT_SPECIFICATION
    return data_file


def _instance_bounds(grid_properties: dict, metadata: dict) -> dict:
    """ Bounds of the feature instance, in horizontalCRS units.

    Explicit bounds in grid_properties (keyed by the S-100 attribute names) are used unchanged. Otherwise the
    bounds come from the node extent minx/maxx/miny/maxy, widened by half a cell when dataOffsetCode is 5.
    """
    if all(name in grid_properties for name in BOUND_NAMES):
        return {name: numpy.float64(grid_properties[name]) for name in BOUND_NAMES}

    if metadata.get("dataOffsetCode", 1) == 5:
        half_x = 0.5 * grid_properties["cellsize_x"]
        half_y = 0.5 * grid_properties["cellsize_y"]
    else:
        half_x = half_y = 0.0
    return {
        "westBoundLongitude": numpy.float64(grid_properties["minx"]) - half_x,
        "eastBoundLongitude": numpy.float64(grid_properties["maxx"]) + half_x,
        "southBoundLatitude": numpy.float64(grid_properties["miny"]) - half_y,
        "northBoundLatitude": numpy.float64(grid_properties["maxy"]) + half_y,
    }


def update_metadata(data_file, grid_properties: dict, metadata: dict, geographic_bounds: dict = None) -> S111File:
    """ Updates an S111File object based on dynamic metadata, including both levels of bounding box.

    Parameters
    ----------
    data_file
        S111File object
    grid_properties
        As for the 2.0 update_metadata. It may also hold the instance bounds explicitly, keyed by
        westBoundLongitude, eastBoundLongitude, southBoundLatitude and northBoundLatitude, in horizontalCRS units.
        Explicit bounds are written exactly as given (64-bit).
    metadata
        As for the 2.0 update_metadata.
    geographic_bounds
        The root-level bounds as a dict with the same four keys, in EPSG:4326 decimal degrees. It is required
        when horizontalCRS is not 4326, because the root-level bounds must always be geographic.

    Returns
    -------
    data_file
        An S111File object updated by this function.
    """
    # Times, numGRP, numInstances and dataDynamicity are unchanged from 2.0. The root bounds it writes are replaced below.
    v2_0_utils.update_metadata(data_file, grid_properties, metadata)

    root = data_file.root
    instances = root.surface_current.surface_current
    instance = instances[len(instances) - 1]

    bounds = _instance_bounds(grid_properties, metadata)
    for name, prop in BOUND_PROPERTIES.items():
        setattr(instance, prop, bounds[name])

    if geographic_bounds is None:
        if int(root.horizontal_crs) != GEOGRAPHIC_CRS:
            raise S111Exception(f"horizontalCRS is EPSG:{int(root.horizontal_crs)}, so the root-level bounds cannot be "
                                f"taken from the grid; pass geographic_bounds (EPSG:4326 degrees)")
        geographic_bounds = bounds
    missing = [name for name in BOUND_NAMES if name not in geographic_bounds]
    if missing:
        raise S111Exception(f"geographic_bounds is missing {missing}")
    for name, prop in BOUND_PROPERTIES.items():
        setattr(root, prop, geographic_bounds[name])

    return data_file