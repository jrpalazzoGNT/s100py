""" Tests for the PROPOSED S-111 Edition 2.1: float64 feature instance bounds and the DCF3 domainExtent.polygon """
import datetime

import h5py
import numpy
import pytest

from s100py import s100
from s100py.s111 import v2_0, v2_1

ISSUANCE = datetime.datetime(2026, 12, 8, 0, 0, 0)
UTM_8N = 32608
BOUNDS = ("westBoundLongitude", "eastBoundLongitude", "southBoundLatitude", "northBoundLatitude")
# EPSG:4326 root bounds of the S-102 tile 102US004AK5LI262287 (UTM 8N)
GEOGRAPHIC_BOUNDS = dict(zip(BOUNDS, (-135.59998, -134.9999, 56.398552, 56.70144)))


def make_metadata(horizontal_crs=UTM_8N):
    return {
        'horizontalCRS': horizontal_crs,
        'geographicIdentifier': 'Alaska, Southeast',
        'speedUncertainty': -1.0,
        'directionUncertainty': -1.0,
        'verticalUncertainty': -1.0,
        'horizontalPositionUncertainty': -1.0,
        'surfaceCurrentDepth': 0,
        'depthTypeIndex': 1,
        'commonPointRule': 3,
        'interpolationType': 10,
        'dataDynamicity': 5,
        'methodCurrentsProduct': 'Synthetic_test_field',
        'dateTimeOfFirstRecord': '20261208T010000Z',
        'verticalCS': 6498,
        'verticalDatumReference': 1,
        'verticalCoordinateBase': 2,
        'verticalDatum': 48,
        'datasetDeliveryInterval': 'PT6H',
        'issueDate': ISSUANCE,
        'issueTime': ISSUANCE,
    }


@pytest.fixture
def nodes():
    """ Irregular UTM 8N node positions with sub-millimetre digits that float32 cannot hold """
    rng = numpy.random.default_rng(111)
    count = 400
    x = 463000.0 + rng.uniform(0.0, 7000.0, count)
    y = 6251000.0 + rng.uniform(0.0, 7000.0, count)
    return x, y


def dcf3_file(path, x, y):
    """ An open, unwritten v2.1 DCF3 file with one instance and one time step """
    data_file = v2_1.utils.create_s111(str(path), 3)
    v2_1.utils.add_surface_current_instance(data_file)
    metadata = make_metadata()
    v2_1.utils.add_metadata(metadata, data_file)
    grid = {'longitude': x, 'latitude': y, 'nodes': x.size,
            'minx': x.min(), 'maxx': x.max(), 'miny': y.min(), 'maxy': y.max()}
    speed = numpy.full(x.size, 1.25)
    direction = numpy.linspace(0.0, 359.9, x.size)
    v2_1.utils.add_data_from_arrays(speed, direction, data_file, grid, ISSUANCE + datetime.timedelta(hours=1), 3)
    return data_file, grid, metadata


def finish(data_file, grid, metadata):
    v2_1.utils.update_metadata(data_file, grid, metadata, geographic_bounds=GEOGRAPHIC_BOUNDS)
    v2_1.utils.write_data_file(data_file)


def signed_area(ring):
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * numpy.sum(x[:-1] * y[1:] - x[1:] * y[:-1])


def test_dcf2_instance_bounds_are_float64_and_root_bounds_float64(tmp_path):
    bounds64 = dict(zip(BOUNDS, (462966.7683240640, 500006.7935175094, 6250600.6847725604, 6284152.6803708132)))
    nx, ny = 4, 3
    cellsize_x = (bounds64["eastBoundLongitude"] - bounds64["westBoundLongitude"]) / nx
    cellsize_y = (bounds64["northBoundLatitude"] - bounds64["southBoundLatitude"]) / ny
    minx = bounds64["westBoundLongitude"] + cellsize_x / 2
    miny = bounds64["southBoundLatitude"] + cellsize_y / 2
    grid = {'minx': minx, 'maxx': minx + (nx - 1) * cellsize_x, 'miny': miny, 'maxy': miny + (ny - 1) * cellsize_y,
            'cellsize_x': cellsize_x, 'cellsize_y': cellsize_y, 'nx': nx, 'ny': ny, **bounds64}
    metadata = dict(make_metadata(), dataOffsetCode=5)

    path = tmp_path / "dcf2.h5"
    data_file = v2_1.utils.create_s111(str(path), 2)
    v2_1.utils.add_surface_current_instance(data_file)
    v2_1.utils.add_metadata(metadata, data_file)
    speed = numpy.full((ny, nx), 1.5)
    direction = numpy.full((ny, nx), 90.0)
    v2_1.utils.add_data_from_arrays(speed, direction, data_file, grid, ISSUANCE + datetime.timedelta(hours=1), 2)
    finish(data_file, grid, metadata)

    with h5py.File(path, "r") as f:
        assert f.attrs["productSpecification"] == v2_1.PRODUCT_SPECIFICATION
        instance = f["SurfaceCurrent/SurfaceCurrent.01"]
        for name in BOUNDS:
            assert instance.attrs.get_id(name).dtype == numpy.float64
            assert instance.attrs[name] == bounds64[name]
            assert f.attrs.get_id(name).dtype == numpy.float64
            assert f.attrs[name] == numpy.float64(GEOGRAPHIC_BOUNDS[name])


def test_update_metadata_requires_geographic_bounds_for_projected_crs(tmp_path, nodes):
    data_file, grid, metadata = dcf3_file(tmp_path / "no_geo_bounds.h5", *nodes)
    with pytest.raises(v2_1.S111Exception):
        v2_1.utils.update_metadata(data_file, grid, metadata)
    data_file.close()
