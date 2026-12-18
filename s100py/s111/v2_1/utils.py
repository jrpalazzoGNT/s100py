""" Functions to create S-111 Edition 2.1 (PROPOSED) data.

Same workflow as :mod:`s100py.s111.v2_0.utils`. The differences are:

* Files are created with the Edition 2.1 classes, so feature instance bounds are written as float64.
* update_metadata() writes the feature instance (SurfaceCurrent.NN) bounds, which 2.0 never writes.
* update_metadata() writes root-level bounds only in EPSG:4326. With a projected horizontalCRS you have to
  pass geographic_bounds; 2.0 would write the grid's projected coordinates there.
* add_domain_extent_polygon() adds a domainExtent.polygon to an irregular grid (DCF3) feature instance.
"""
import numpy
import logging
import sys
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


def _get_S111File(output_file):
    """ Small helper function to convert the output_file parameter into a S111File"""
    if isinstance(output_file, S111File):
        data_file = output_file
    else:
        try:
            data_file = S111File(output_file, "w")
        except TypeError as typeerr:
            msg = "Failed to create S111File using {}".format(str(output_file))
            logging.error(msg)
            raise type(typeerr)(msg).with_traceback(sys.exc_info()[2])

    return data_file


def create_s111(output_file, dcf, speed_uncertainty=False, direction_uncertainty=False) -> S111File:
    """ Creates or updates an S111File object.
    Default values are set for any data that doesn't have options
    or are mandatory to be filled in the S111 spec.

    Parameters
    ----------
    output_file
        S111File object
    dcf
       S100 Data Coding Format (Int)
    speed_uncertainty
       (Bool, optional, default is False) Feature attribute characterising
       the accuracy of a speed value, or of the magnitude component of
       a velocity. The estimate is as defined within a particular confidence
       level and expressed as a positive value, if True the feature attribute
       and default values are added to Group_F.
    direction_uncertainty
       (Bool, optional, default is False) Feature attribute characterising
       the best estimate of the accuracy of a bearing, if True the feature
       attribute and default values are added to Group_F.

    Returns
    -------
    data_file
        The S111File object created or updated by this function.


    """
    data_file = _get_S111File(output_file)

    root = data_file.root
    root.surface_current = data_file.make_container_for_dcf(dcf)
    root.surface_current.surface_current_create()

    root.feature_information_create()
    group_f = root.feature_information
    group_f.feature_code_create()
    group_f.surface_current_feature_dataset_create()

    surface_current_feature_dataset = root.feature_information.surface_current_feature_dataset
    data_file.set_feature_information_defaults(surface_current_feature_dataset)

    if speed_uncertainty:
        data_file.set_speed_uncertainty_defaults(surface_current_feature_dataset)
    if direction_uncertainty:
        data_file.set_direction_uncertainty_defaults(surface_current_feature_dataset)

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

def add_metadata(metadata: dict, data_file) -> S111File:
    """ Same as the 2.0 add_metadata but stamps the Edition 2.1 productSpecification. """
    v2_0_utils.add_metadata(metadata, data_file)
    data_file.root.product_specification = PRODUCT_SPECIFICATION
    return data_file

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