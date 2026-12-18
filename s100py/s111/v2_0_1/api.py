from __future__ import annotations

from typing import Sequence, Tuple, Type

import numpy

from ...s1xx import S1xxGridsBase, s1xx_sequence_types
from ...s100.v5_2.api import NumberOfNodes, FeatureInstanceBase
from ..v2_0 import api as v2_0
from ..v2_0.api import *  # noqa: F401,F403 -- re-export the unchanged Edition 2.0 classes and constants
from ..v2_0.api import S111Exception

EDITION = 2.01
PRODUCT_SPECIFICATION = 'INT.IHO.S-111.2.0.1'

CHANGELOG = v2_0.CHANGELOG + """
v2.0.1 (PROPOSED)
"""


def axis_names_of(container) -> Tuple[str, ...]:
    """ The feature container's axisNames as a tuple of str, whether set in memory or read from a file """
    try:
        names = container.axis_names
    except (KeyError, AttributeError):
        return ()
    names = numpy.asarray(names[()])
    return tuple(n.decode("utf-8") if isinstance(n, bytes) else str(n) for n in names.ravel())

class GeometryValuesDataset(S1xxGridsBase):
    __longitude_hdf_name__ = "longitude"
    __latitude_hdf_name__ = "latitude"

    @property
    def __version__(self) -> int:
        return 1

    @property
    def metadata_name(self) -> str:
        """ The plain text name of the dataset"""
        return "geometryValues"

    @property
    def longitude(self) -> s1xx_sequence:
        """Get the data"""
        return self._attributes[self.__longitude_hdf_name__]

    @longitude.setter
    def longitude(self, val: s1xx_sequence):
        """Potential validation or other checks/changes to incoming data"""
        self._attributes[self.__longitude_hdf_name__] = val

    @property
    def __longitude_type__(self) -> s1xx_sequence:
        """S100 Datatype"""
        return numpy.ndarray

    @property
    def longitude_dtype(self) -> Type[float]:
        """S100 Datatype"""
        return numpy.float32

    def longitude_create(self):
        """ Creates a blank, empty or zero value for longitude"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.longitude = self.__longitude_type__([], self.longitude_dtype)

    @property
    def latitude(self) -> s1xx_sequence:
        """Get the data"""
        return self._attributes[self.__latitude_hdf_name__]

    @latitude.setter
    def latitude(self, val: s1xx_sequence):
        """Potential validation or other checks/changes to incoming data"""
        self._attributes[self.__latitude_hdf_name__] = val

    @property
    def __latitude_type__(self) -> s1xx_sequence:
        """S100 Datatype"""
        return numpy.ndarray

    @property
    def latitude_dtype(self) -> Type[float]:
        """S100 Datatype"""
        return numpy.float32

    def latitude_create(self):
        """ Creates a blank, empty or zero value for latitude"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.latitude = self.__latitude_type__([], self.latitude_dtype)

    def get_write_order(self):
        """Specify order of attributes for ordered dict"""
        return [self.__longitude_hdf_name__, self.__latitude_hdf_name__]

    def get_compound_dtype(self):
        return [self.longitude_dtype, self.latitude_dtype]


class PositioningGroup(S1xxObject):
    __geometry_values_hdf_name__ = "geometryValues"
    __triangles_hdf_name__ = "triangles"
    __adjacency_hdf_name__ = "adjacency"

    @property
    def __version__(self) -> int:
        return 1

    @property
    def metadata_name(self) -> str:
        """ The plain text name of the group

        Returns:
            str: Name of the group
        """
        return "Positioning"

    @property
    def metadata_type(self) -> type:
        return GeometryValuesDataset

    @property
    def geometry_values(self) -> GeometryValuesDataset:
        """Get the data"""
        return self._attributes[self.__geometry_values_hdf_name__]

    @geometry_values.setter
    def geometry_values(self, val: GeometryValuesDataset):
        self._attributes[self.__geometry_values_hdf_name__] = val

    @property
    def __geometry_values_type__(self) -> Type[GeometryValuesDataset]:
        """S100 Datatype"""
        return GeometryValuesDataset

    def geometry_values_create(self):
        """ Creates a blank, empty or zero value for geometry_values"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.geometry_values = self.__geometry_values_type__()

    @property
    def triangles(self) -> s1xx_sequence:
        return self._attributes[self.__triangles_hdf_name__]

    @triangles.setter
    def triangles(self, val: s1xx_sequence):
        self._attributes[self.__triangles_hdf_name__] = val

    @property
    def __triangles_type__(self) -> Type[numpy.array]:
        return numpy.ndarray

    def triangles_create(self):
        """ Creates a blank, empty or zero value for triangles"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.triangles = numpy.array([0, 0, 0], dtype=numpy.int32)

    @property
    def adjacency(self) -> s1xx_sequence:
        return self._attributes[self.__adjacency_hdf_name__]

    @adjacency.setter
    def adjacency(self, val: s1xx_sequence):
        self._attributes[self.__adjacency_hdf_name__] = val

    @property
    def __adjacency_type__(self) -> Type[numpy.array]:
        return numpy.ndarray

    def adjacency_create(self):
        """ Creates a blank, empty or zero value for adjacency"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.adjacency = numpy.array([0, 0, 0], dtype=numpy.int32)


class Positions:
    __positioning_hdf_name__ = "Positioning"

    @property
    def positioning(self) -> S1xxObject:
        """Defines the conversion from python naming to HDF5 (S104) naming"""
        return self._attributes[self.__positioning_hdf_name__]

    @positioning.setter
    def positioning(self, val: S1xxObject):
        self._attributes[self.__positioning_hdf_name__] = val

    @property
    def __positioning_type__(self):
        """Defines datatype"""
        return PositioningGroup

    def positioning_create(self):
        """ Creates a blank, empty or zero value for positioning"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.positioning = self.__positioning_type__()

class FeatureInstanceDCF3(Positions, NumberOfNodes, FeatureInstanceBase):
    """ Data Coding Format 3 is the Ungeorectified grid format from table 10c-12 in S100 spec.
    """
    @property
    def __positioning_type__(self):
        return PositioningGroup

class SurfaceCurrentContainerBase:
    """ This is the SurfaceCurrent right off the root of the HDF5 which has possible attributes from S100 spec table 10c-10
    This will hold child groups named SurfaceCurrent.NN
    """

    #: Basic template for the name of the attribute
    #: Attribute name will be automatically determined based on the containing list's index
    __surface_current_hdf_name__ = SURFACE_CURRENT + r"[\._]\d+"
    __min_dataset_current_speed_hdf_name__ = "minDatasetCurrentSpeed"
    __max_dataset_current_speed_hdf_name__ = "maxDatasetCurrentSpeed"
    __method_currents_product_hdf_name__ = "methodCurrentsProduct"
    __type_of_current_data_hdf_name__ = "typeOfCurrentData"

    @property
    def __version__(self) -> int:
        return 1

    def surface_current_create(self):
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.surface_current = self.__surface_current_type__()

    @property
    def surface_current(self) -> S111MetadataListBase:
        """ The surface current data, a list of SurfaceCurrent
        Returns
        -------
        S111_MetadataList_base
            Contains a list of SurfaceCurrent objects via the SurfaceCurrent_List class
        """
        return self._attributes[self.__surface_current_hdf_name__]

    @surface_current.setter
    def surface_current(self, val: S111MetadataListBase):
        self._attributes[self.__surface_current_hdf_name__] = val

    @property
    def min_dataset_current_speed(self) -> S1xxObject:
        return self._attributes[self.__min_dataset_current_speed_hdf_name__]

    @min_dataset_current_speed.setter
    def min_dataset_current_speed(self, val: S1xxObject):
        self._attributes[self.__min_dataset_current_speed_hdf_name__] = val

    @property
    def __min_dataset_current_speed_type__(self) -> Type[numpy.float32]:
        return numpy.float32

    def min_dataset_current_speed_create(self):
        """ Creates a blank, empty or zero value for min_dataset_current_speed"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.min_dataset_current_speed = self.__min_dataset_current_speed_type__()

    @property
    def max_dataset_current_speed(self) -> S1xxObject:
        return self._attributes[self.__max_dataset_current_speed_hdf_name__]

    @max_dataset_current_speed.setter
    def max_dataset_current_speed(self, val: S1xxObject):
        self._attributes[self.__max_dataset_current_speed_hdf_name__] = val

    @property
    def __max_dataset_current_speed_type__(self) -> Type[numpy.float32]:
        return numpy.float32

    def max_dataset_current_speed_create(self):
        """ Creates a blank, empty or zero value for max_dataset_current_speed"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.max_dataset_current_speed = self.__max_dataset_current_speed_type__()

    @property
    def method_currents_product(self) -> S1xxObject:
        return self._attributes[self.__method_currents_product_hdf_name__]

    @method_currents_product.setter
    def method_currents_product(self, val: S1xxObject):
        self._attributes[self.__method_currents_product_hdf_name__] = val

    @property
    def __method_currents_product_type__(self) -> Type[str]:
        return str

    def method_currents_product_create(self):
        """ Creates a blank, empty or zero value for method_currents_product"""
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.method_currents_product = self.__method_currents_product_type__()

    @property
    def type_of_current_data(self) -> DATA_DYNAMICITY:
        return self._attributes[self.__type_of_current_data_hdf_name__]

    @type_of_current_data.setter
    def type_of_current_data(self, val: Union[int, str, DATA_DYNAMICITY]):
        self.set_enum_attribute(val, self.__type_of_current_data_hdf_name__, self.__type_of_current_data_type__)

    @property
    def __type_of_current_data_type__(self) -> Type[DATA_DYNAMICITY]:
        return DATA_DYNAMICITY

    def type_of_current_data_create(self):
        """ Creates a value using the first item in the enumeration of type_of_current_data"""
        # Make the enum into a list and take the first value
        # noinspection PyAttributeOutsideInit
        # pylint: disable=attribute-defined-outside-init
        self.type_of_current_data = list(self.__type_of_current_data_type__)[0]

class SurfaceCurrentFeatureInstanceDCF2(FeatureInstanceDCF2, SurfaceCurrentFeatureInstanceBase):
    @property
    def __number_of_times_type__(self) -> Type[int]:
        return numpy.uint32

    @property
    def __time_record_interval_type__(self) -> Type[int]:
        return numpy.uint16


class SurfaceCurrentFeatureInstanceDCF3(FeatureInstanceDCF3, 
                                        SurfaceCurrentFeatureInstanceBase):
    @property
    def __number_of_nodes_type__(self) -> Type[int]:
        return numpy.uint32

    @property
    def __number_of_times_type__(self) -> Type[int]:
        return numpy.uint32

    @property
    def __time_record_interval_type__(self) -> Type[int]:
        return numpy.uint16

class SurfaceCurrentListDCF2(SurfaceCurrentListBase):
    @property
    def metadata_type(self) -> Type[SurfaceCurrentFeatureInstanceBase]:
        return SurfaceCurrentFeatureInstanceDCF2


class SurfaceCurrentListDCF3(SurfaceCurrentListBase):
    @property
    def metadata_type(self) -> Type[SurfaceCurrentFeatureInstanceBase]:
        return SurfaceCurrentFeatureInstanceDCF3


class SurfaceCurrentContainerDCF2(FeatureContainerDCF2, SurfaceCurrentContainerBase):
    @property
    def __surface_current_type__(self):
        return SurfaceCurrentListDCF2


class SurfaceCurrentContainerDCF3(FeatureContainerDCF3, SurfaceCurrentContainerBase):
    @property
    def __surface_current_type__(self):
        return SurfaceCurrentListDCF3

class S111File(v2_0.S111File):
    """ HDF5 file object for the proposed S-111 Edition 2.1 """
    PRODUCT_SPECIFICATION = PRODUCT_SPECIFICATION

    @staticmethod
    def make_container_for_dcf(data_coding_format):
        if data_coding_format == 2:
            return SurfaceCurrentContainerDCF2()
        if data_coding_format == 3:
            return SurfaceCurrentContainerDCF3()
        # Other DCFs are not supported in Edition 2.0 either, so let 2.0 raise the matching error.
        return v2_0.S111File.make_container_for_dcf(data_coding_format)

    def write(self):
        super().write()