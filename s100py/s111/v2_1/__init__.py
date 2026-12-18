"""
S-111 Python Utilities -- Edition 2.1 (PROPOSED)

Same as Edition 2.0, except that feature instance bounding boxes are stored as 64-bit floats and irregular grid
(DCF3) feature instances may carry a domainExtent.polygon named after the axisNames.
"""
from .api import SurfaceCurrentUncertaintyInformation, SurfaceCurrentUncertaintyDataset, SurfaceCurrentValues, \
    SurfaceCurrentGroup, SurfaceCurrentGroupList, SurfaceCurrentFeatureDataset, SurfaceCurrentContainerBase, GroupF, \
    S111Root, S111File, S111Exception, PRODUCT_SPECIFICATION, EDITION

from .utils import create_s111, add_metadata, add_data_from_arrays, update_metadata, write_data_file

__all__ = ["api", "utils"]
