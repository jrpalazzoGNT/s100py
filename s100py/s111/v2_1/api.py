from __future__ import annotations

from typing import Sequence, Tuple, Type

import numpy

from ...s1xx import S1xxGridsBase, s1xx_sequence_types
from ..v2_0 import api as v2_0
from ..v2_0.api import *  # noqa: F401,F403 -- re-export the unchanged Edition 2.0 classes and constants
from ..v2_0.api import S111Exception
from ...s100.v5_2.api import GeographicBoundingBox 

EDITION = 2.1
PRODUCT_SPECIFICATION = 'INT.IHO.S-111.2.1'

CHANGELOG = v2_0.CHANGELOG + """
v2.1 (PROPOSED)
* Feature instance (SurfaceCurrent.NN) attributes westBoundLongitude, eastBoundLongitude,
  southBoundLatitude and northBoundLatitude are stored as 64-bit floats (H5T_IEEE_F64LE) instead of
  32-bit floats (H5T_IEEE_F32LE).
  These bounds are expressed in the dataset's horizontalCRS. For a projected CRS a 32-bit float cannot
  resolve the coordinates finely enough: in UTM, a northing of 6,250,000 m is only representable to
  0.5 m and a northing of 9,980,000 m to 1.0 m. That is coarser than gridOriginLongitude and
  gridOriginLatitude, which are already 64-bit, so the 32-bit bounds cannot match the grid they describe.
* Root-level bounds are unchanged: 32-bit and always in EPSG:4326, as S-100 requires.
* Irregular grid (dataCodingFormat 3) feature instances may carry the S-100 domainExtent.polygon dataset:
  one record per polygon vertex, a compound of two 64-bit floats whose components are named (and ordered)
  as the feature container's axisNames, in horizontalCRS units. The ring is stored closed (first vertex
  repeated last). It is written in addition to the bounding box, so readers that use only the bounds still work.
"""


def axis_names_of(container) -> Tuple[str, ...]:
    """ The feature container's axisNames as a tuple of str, whether set in memory or read from a file """
    try:
        names = container.axis_names
    except (KeyError, AttributeError):
        return ()
    names = numpy.asarray(names[()])
    return tuple(n.decode("utf-8") if isinstance(n, bytes) else str(n) for n in names.ravel())

class Float64InstanceBounds:
    """ Mixin that changes the storage type of the four feature instance bounding box attributes to float64.

    It must come before the S-100 FeatureInstance base in the MRO so that these type properties take precedence
    over the float32 types in S-100 GeographicBoundingBox.
    """

    @property
    def __west_bound_longitude_type__(self) -> Type[numpy.float64]:
        return numpy.float64

    @property
    def __east_bound_longitude_type__(self) -> Type[numpy.float64]:
        return numpy.float64

    @property
    def __south_bound_latitude_type__(self) -> Type[numpy.float64]:
        return numpy.float64

    @property
    def __north_bound_latitude_type__(self) -> Type[numpy.float64]:
        return numpy.float64


class SurfaceCurrentFeatureInstanceDCF2(Float64InstanceBounds, v2_0.SurfaceCurrentFeatureInstanceDCF2):
    pass


class SurfaceCurrentFeatureInstanceDCF3(Float64InstanceBounds,
                                        v2_0.SurfaceCurrentFeatureInstanceDCF3):
    pass

class SurfaceCurrentListDCF2(v2_0.SurfaceCurrentListDCF2):
    @property
    def metadata_type(self) -> Type[SurfaceCurrentFeatureInstanceDCF2]:
        return SurfaceCurrentFeatureInstanceDCF2


class SurfaceCurrentListDCF3(v2_0.SurfaceCurrentListDCF3):
    @property
    def metadata_type(self) -> Type[SurfaceCurrentFeatureInstanceDCF3]:
        return SurfaceCurrentFeatureInstanceDCF3


class SurfaceCurrentContainerDCF2(v2_0.SurfaceCurrentContainerDCF2):
    @property
    def __surface_current_type__(self):
        return SurfaceCurrentListDCF2


class SurfaceCurrentContainerDCF3(v2_0.SurfaceCurrentContainerDCF3):
    @property
    def __surface_current_type__(self):
        return SurfaceCurrentListDCF3

class S111Root(v2_0.S111Root):

    @property
    def __west_bound_longitude_type__(self):
        return numpy.float64

    @property
    def __east_bound_longitude_type__(self):
        return numpy.float64

    @property
    def __south_bound_latitude_type__(self):
        return numpy.float64

    @property
    def __north_bound_latitude_type__(self):
        return numpy.float64

class S111File(S100File):
    """ HDF5 file object"""
    PRODUCT_SPECIFICATION = PRODUCT_SPECIFICATION

    @staticmethod
    def make_container_for_dcf(data_coding_format):
        if data_coding_format == 2:
            container = SurfaceCurrentContainerDCF2()
        elif data_coding_format == 3:
            container = SurfaceCurrentContainerDCF3()
        elif data_coding_format == 1:
            raise S111Exception(f"DCF {data_coding_format} is supported in S-111 Edition 2.0.0, but not"
                                f"currently supported in s100py")
        elif data_coding_format == 4:
            raise S111Exception(f"DCF {data_coding_format} is supported in S-111 Edition 2.0.0, but not"
                                f"currently supported in s100py")
        elif data_coding_format == 8:
            raise S111Exception(f"DCF {data_coding_format} is supported in S-111 Edition 2.0.0, but not"
                                f"currently supported in s100py")
        else:
            raise S111Exception(f"DCF {data_coding_format} is not an allowed valude in S-111 Edition 2.0.0")
        return container

    @staticmethod
    def set_feature_information_defaults(surface_current_feature_dataset):
        """
        Surface Current Speed is the rate of motion, speed is a scalar,
        having magnitude only and the Surface Current Direction is the
        direction toward which a surface current is flowing, called the
        set of the surface current. Default values are set for any data
        that don't have options or are mandatory.

        Parameters
        ----------
        surface_current_feature_dataset
            surface current feature information object

        """
        surface_current_speed_info = surface_current_feature_dataset.append_new_item()
        surface_current_speed_info.code = "surfaceCurrentSpeed"
        surface_current_speed_info.name = "Surface Current Speed"
        surface_current_speed_info.unit_of_measure = "knot"
        surface_current_speed_info.datatype = "H5T_FLOAT"
        surface_current_speed_info.fill_value = f"{FILLVALUE_CURRENTS:0.02f}"
        surface_current_speed_info.lower = "0.00"
        surface_current_speed_info.upper = "99.00"
        surface_current_speed_info.closure = "geSemiInterval"

        surface_current_direction_info = surface_current_feature_dataset.append_new_item()
        surface_current_direction_info.code = "surfaceCurrentDirection"
        surface_current_direction_info.name = "Surface Current Direction"
        surface_current_direction_info.unit_of_measure = "degree"
        surface_current_direction_info.datatype = "H5T_FLOAT"
        surface_current_direction_info.fill_value = f"{FILLVALUE_CURRENTS:0.01f}"
        surface_current_direction_info.lower = "0.0"
        surface_current_direction_info.upper = "359.9"
        surface_current_direction_info.closure = "closedInterval"

    @staticmethod
    def set_speed_uncertainty_defaults(surface_current_feature_dataset):
        """
        Estimate characterising the accuracy of a speed value, or of the magnitude
        component of a velocity. The estimate is as defined within a particular
        confidence level and expressed as a positive value. Default values are set
        for any data that don't have options or are mandatory (Optional Attribute)

        Parameters
        ----------
        surface_current_feature_dataset
            surface current feature information object

        """

        speed_uncertainty_info = surface_current_feature_dataset.append_new_item()
        speed_uncertainty_info.code = "speedUncertainty"
        speed_uncertainty_info.name = "Speed Uncertainty"
        speed_uncertainty_info.unit_of_measure = "knot"
        speed_uncertainty_info.datatype = "H5T_FLOAT"
        speed_uncertainty_info.fill_value = f"{FILLVALUE_UNCERTAINTY:0.02f}"
        speed_uncertainty_info.lower = "0.00"
        speed_uncertainty_info.upper = "99.00"
        speed_uncertainty_info.closure = "geSemiInterval"

    @staticmethod
    def set_direction_uncertainty_defaults(surface_current_feature_dataset):
        """
        The best estimate of the accuracy of a bearing. Default values are set
        for any data that don't have options or are mandatory (Optional Attribute)

        Parameters
        ----------
        surface_current_feature_dataset
            surface current feature information object

        """

        direction_uncertainty_info = surface_current_feature_dataset.append_new_item()
        direction_uncertainty_info.code = "directionUncertainty"
        direction_uncertainty_info.name = "Direction Uncertainty"
        direction_uncertainty_info.unit_of_measure = "degree"
        direction_uncertainty_info.datatype = "H5T_FLOAT"
        direction_uncertainty_info.fill_value = str(FILLVALUE_UNCERTAINTY)
        direction_uncertainty_info.lower = "0.0"
        direction_uncertainty_info.upper = "359.9"
        direction_uncertainty_info.closure = "closedInterval"

    def write(self):
        super().write()

    def __init__(self, *args, **kywrds):
        super().__init__(*args, root=S111Root, **kywrds)
        # when reading from a file we need to look inside the DataCodingFormat to know what type of object to create
        try:
            container_key = f'/{SURFACE_CURRENT}'
            dcf = self[container_key].attrs['dataCodingFormat']

        except KeyError:  # must not be reading an existing file or doesn't have data for some reason
            pass
        else:
            self.root.surface_current = self.make_container_for_dcf(dcf)
            self.root.surface_current.read(self[container_key])