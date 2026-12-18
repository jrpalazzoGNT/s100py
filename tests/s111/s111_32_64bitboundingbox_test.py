import os
import h5py
from osgeo import osr
import numpy
import json
import datetime

from s100py.s111 import v2_0_1 as s111_2_0_1
from s100py.s111 import v2_1 as s111_2_1
from s100py.s102 import v3_0 as s10230

'''
S-111 64 float and 32 float coordinate Tests
'''
def make_projected_tile(
    minx, maxx, miny, maxy,
    nx, ny,
    dtype
    ):
        # Reference geometry is always Float64
        minx64 = numpy.float64(minx)
        maxx64 = numpy.float64(maxx)
        miny64 = numpy.float64(miny)
        maxy64 = numpy.float64(maxy)

        # Calculate spacing using Float64
        cellsize_x = (maxx64 - minx64) / (nx - 1)
        cellsize_y = (maxy64 - miny64) / (ny - 1)

        # Apply storage precision only to bounds
        return {
            'minx': float(dtype(minx64)),
            'maxx': float(dtype(maxx64)),
            'miny': float(dtype(miny64)),
            'maxy': float(dtype(maxy64)),
            'cellsize_x': float(cellsize_x),
            'cellsize_y': float(cellsize_y),
            'nx': nx,
            'ny': ny
        }

def get_geographic_bounds(grid, transform):

    corners = [
        transform.TransformPoint(grid['minx'], grid['miny']),
        transform.TransformPoint(grid['maxx'], grid['miny']),
        transform.TransformPoint(grid['minx'], grid['maxy']),
        transform.TransformPoint(grid['maxx'], grid['maxy'])
    ]

    return {
        'westBoundLongitude': min(p[0] for p in corners),
        'eastBoundLongitude': max(p[0] for p in corners),
        'southBoundLatitude': min(p[1] for p in corners),
        'northBoundLatitude': max(p[1] for p in corners)
    }

def analyze_float_precision(value, label):
    f64 = numpy.float64(value)
    f32 = numpy.float32(value)

    # Float32 spacing at this magnitude
    spacing = numpy.spacing(f32)

    # Difference introduced by casting
    error = float(f32) - float(f64)

    # Express error in Float32 ULPs
    ulp_error = error / float(spacing)

    print("\n" + "=" * 55)
    print(label)
    print("=" * 55)

    print(f"Float64 reference: {f64:.12f}")
    print(f"Float32 stored:   {f32:.12f}")
    print(f"Float32 spacing:  {spacing:.12f} m")
    print(f"Absolute error:   {abs(error):.12f} m")
    print(f"Signed error:     {error:.12f} m")
    print(f"Error in ULP (Unit in the Last Place): {ulp_error:.6f}")

def compare_tile_boundaries(grid_a, grid_b, label):
    # Shared boundary: right edge of A and left edge of B
    edge_a = numpy.array([
        grid_a['maxx'],
        grid_a['miny'],
        grid_a['maxy']
    ], dtype=numpy.float64)

    edge_b = numpy.array([
        grid_b['minx'],
        grid_b['miny'],
        grid_b['maxy']
    ], dtype=numpy.float64)

    # Compare shared X boundary
    x_difference = edge_b[0] - edge_a[0]

    # Compare Y extents
    y_min_difference = edge_b[1] - edge_a[1]
    y_max_difference = edge_b[2] - edge_a[2]

    print(f"\n{'=' * 45}")
    print(label)
    print('=' * 45)

    print(f"Tile A right edge: {edge_a[0]:.12f} m")
    print(f"Tile B left edge:  {edge_b[0]:.12f} m")

    print(f"\nX boundary difference: {x_difference:.12f} m")
    print(f"Y minimum difference:  {y_min_difference:.12f} m")
    print(f"Y maximum difference:  {y_max_difference:.12f} m")

    if x_difference > 0:
        print(f"\nGAP: {x_difference:.12f} m")
    elif x_difference < 0:
        print(f"\nOVERLAP: {abs(x_difference):.12f} m")
    else:
        print("\nPERFECT X ALIGNMENT")

    if y_min_difference == 0 and y_max_difference == 0:
        print("Y extents align")
    else:
        print("Y extents do not align.")

'''
Test 1: Chile - UTM Zone 19S (EPSG:32719)
'''
# Source CRS
source_srs = osr.SpatialReference()
source_srs.ImportFromEPSG(4326)
source_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

# Target CRS: UTM Zone 19S
target_srs = osr.SpatialReference()
target_srs.ImportFromEPSG(32719)
target_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

# UTM Zone 19S -> Geographic WGS84
utm_srs = osr.SpatialReference()
utm_srs.ImportFromEPSG(32719)
utm_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

geo_srs = osr.SpatialReference()
geo_srs.ImportFromEPSG(4326)
geo_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

transform = osr.CoordinateTransformation(
    source_srs, target_srs
)
reverse_transform = osr.CoordinateTransformation(
    utm_srs, geo_srs
)

speed = numpy.array([
    [0.80, 1.40, 2.40, 0.80],
    [0.95, 1.65, 2.95, 0.95],
    [0.80, 1.40, 2.80, 0.80],
    [0.80, 1.40, 0.80, 0.80],
    [0.80, 1.40, 0.80, 0.80]
])

direction = numpy.array([
    [10.0,  60.0,  60.0, 10.0],
    [190.0, 240.0,  60.0, 190.0],
    [10.0,  60.0,  60.0, 10.0],
    [190.0, 240.0,  60.0, 190.0],
    [190.0, 240.0,  60.0, 190.0,]
])

# All reference coordinates are Float64.
utm_minx = numpy.float64(340376.98147146247)
utm_maxx = numpy.float64(346441.17340963280)

utm_miny = numpy.float64(9793773.5579710864)
utm_maxy = numpy.float64(9805034.3014410771)

# Shared boundary
shared_x = numpy.float64(343409.07744054764)

# Grid dimensions
nx = 4
ny = 5

# Tile A: Western half
grid_a_32 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_a_64 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)

# Tile B: Eastern half
grid_b_32 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_b_64 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)
compare_tile_boundaries(
    grid_a_32, grid_b_32,
    "CHILE - FLOAT32"
)

compare_tile_boundaries(
    grid_a_64, grid_b_64,
    "CHILE - FLOAT64"
)

grid_geo_a = get_geographic_bounds(
    grid_a_64, reverse_transform
)

grid_geo_b = get_geographic_bounds(
    grid_b_64, reverse_transform
)

print("Tile A geographic bounds:", grid_geo_a)
print("Tile B geographic bounds:", grid_geo_b)
analyze_float_precision(shared_x, "SHARED EASTING")
analyze_float_precision(utm_minx, "MINIMUM EASTING")
analyze_float_precision(utm_maxx, "MAXIMUM EASTING")
analyze_float_precision(shared_x, "SHARED EASTING")

analyze_float_precision(utm_miny, "MINIMUM NORTHING")
analyze_float_precision(utm_maxy, "MAXIMUM NORTHING")

datetime_forecast_issuance = datetime.datetime(2026, 12, 2, 12, 0, 0)
datetime_interval = datetime.timedelta(seconds=60)

# Example metadata
metadata = {
    'horizontalCRS': 32719,
    'geographicIdentifier': 'RegionName',
    'speedUncertainty': -1.0, # Default or Unknown values
    'directionUncertainty': -1.0, # Default or Unknown values
    'verticalUncertainty': -1.0, # Default or Unknown values
    'horizontalPositionUncertainty': -1.0, # Default or Unknown values
    'surfaceCurrentDepth': 0,
    'depthTypeIndex': 1, # 1:heightOrDepth
    'commonPointRule': 3, # 3:high
    'interpolationType': 10, # 10:discrete
    'dataDynamicity': 5, # 5:Hydrodynamic model forecast (F)
    'methodCurrentsProduct': 'Hydrodynamic_Model_Forecasts',
    'dateTimeOfFirstRecord': datetime_forecast_issuance,
    'verticalCS': 6498,
    'verticalDatumReference': 1,
    'verticalCoordinateBase': 2, # Only allowed valued 2:verticalDatum
    'verticalDatum': 48,
    'datasetDeliveryInterval': 'PT6H',
    'issueDate': datetime_forecast_issuance,
    'issueTime': datetime_forecast_issuance
}

data_coding_format = 2

data_file = s111_2_0_1.utils.create_s111("111_noaa_precision_southern_hem_adj_a_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_a_32, metadata, grid_geo_a)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_0_1.utils.create_s111("111_noaa_precision_southern_hem_adj_b_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_b_32, metadata, grid_geo_b)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_precision_southern_hem_adj_a_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_a_64, metadata, grid_geo_a)

s111_2_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_precision_southern_hem_adj_b_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_b_64, metadata, grid_geo_b)

s111_2_1.utils.write_data_file(data_file)

'''
Test 2: Alaska - UTM Zone 6N (EPSG:32606)
'''
# Source CRS
source_srs = osr.SpatialReference()
source_srs.ImportFromEPSG(4326)
source_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

# Target CRS: UTM Zone 6N
target_srs = osr.SpatialReference()
target_srs.ImportFromEPSG(32606)
target_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

transform = osr.CoordinateTransformation(
    source_srs, target_srs
)

# UTM Zone 6N to Geographic WGS84
utm_srs = osr.SpatialReference()
utm_srs.ImportFromEPSG(32606)
utm_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

geo_srs = osr.SpatialReference()
geo_srs.ImportFromEPSG(4326)
geo_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

transform = osr.CoordinateTransformation(
    source_srs, target_srs
)
reverse_transform = osr.CoordinateTransformation(
    utm_srs, geo_srs
)


speed = numpy.array([
    [0.80, 1.40, 2.40, 0.80],
    [0.95, 1.65, 2.95, 0.95],
    [0.80, 1.40, 2.80, 0.80],
    [0.80, 1.40, 0.80, 0.80],
    [0.80, 1.40, 0.80, 0.80]
])

direction = numpy.array([
    [10.0,  60.0,  60.0, 10.0],
    [190.0, 240.0,  60.0, 190.0],
    [10.0,  60.0,  60.0, 10.0],
    [190.0, 240.0,  60.0, 190.0],
    [190.0, 240.0,  60.0, 190.0,]
])



# All reference coordinates are Float64.
utm_minx = numpy.float64(584376.98147146247)
utm_maxx = numpy.float64(590441.1734096328)

utm_miny = numpy.float64(6643773.5579710864)
utm_maxy = numpy.float64(6655034.3014410771)

# Shared boundary
shared_x = numpy.float64(587519.28528758313)

# Grid dimensions
nx = 4
ny = 5

# Tile A: Western half
grid_a_32 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_a_64 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)

# Tile B: Eastern half
grid_b_32 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_b_64 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)
compare_tile_boundaries(
    grid_a_32, grid_b_32,
    "ALASKA - FLOAT32"
)

compare_tile_boundaries(
    grid_a_64, grid_b_64,
    "ALASKA - FLOAT64"
)

grid_geo_a = get_geographic_bounds(
    grid_a_64, reverse_transform
)

grid_geo_b = get_geographic_bounds(
    grid_b_64, reverse_transform
)

print("Tile A geographic bounds:", grid_geo_a)
print("Tile B geographic bounds:", grid_geo_b)
analyze_float_precision(shared_x, "SHARED EASTING")
analyze_float_precision(utm_minx, "MINIMUM EASTING")
analyze_float_precision(utm_maxx, "MAXIMUM EASTING")
analyze_float_precision(shared_x, "SHARED EASTING")

analyze_float_precision(utm_miny, "MINIMUM NORTHING")
analyze_float_precision(utm_maxy, "MAXIMUM NORTHING")

datetime_forecast_issuance = datetime.datetime(2026, 12, 2, 12, 0, 0)
datetime_interval = datetime.timedelta(seconds=60)

# Example metadata
metadata = {
    'horizontalCRS': 32606,
    'geographicIdentifier': 'RegionName',
    'speedUncertainty': -1.0, # Default or Unknown values
    'directionUncertainty': -1.0, # Default or Unknown values
    'verticalUncertainty': -1.0, # Default or Unknown values
    'horizontalPositionUncertainty': -1.0, # Default or Unknown values
    'surfaceCurrentDepth': 0,
    'depthTypeIndex': 1, # 1:heightOrDepth
    'commonPointRule': 3, # 3:high
    'interpolationType': 10, # 10:discrete
    'dataDynamicity': 5, # 5:Hydrodynamic model forecast (F)
    'methodCurrentsProduct': 'Hydrodynamic_Model_Forecasts',
    'dateTimeOfFirstRecord': datetime_forecast_issuance,
    'verticalCS': 6498,
    'verticalDatumReference': 1,
    'verticalCoordinateBase': 2, # Only allowed valued 2:verticalDatum
    'verticalDatum': 48,
    'datasetDeliveryInterval': 'PT6H',
    'issueDate': datetime_forecast_issuance,
    'issueTime': datetime_forecast_issuance
}

data_coding_format = 2

data_file = s111_2_0_1.utils.create_s111("111_noaa_precision_northern_hem_adj_a_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_a_32, metadata, grid_geo_a)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_0_1.utils.create_s111("111_noaa_precision_northern_hem_adj_b_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_b_32, metadata, grid_geo_b)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_precision_northern_hem_adj_a_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_a_64, metadata, grid_geo_a)

s111_2_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_precision_northern_hem_adj_b_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_b_64, metadata, grid_geo_b)

s111_2_1.utils.write_data_file(data_file)

'''
Test 3 Anti-Meridian - UTM Zone 60S (EPSG:32760)
'''
# Source CRS: Geographic WGS84
source_srs = osr.SpatialReference()
source_srs.ImportFromEPSG(4326)
source_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

# Target CRS: UTM Zone 60S
target_srs = osr.SpatialReference()
target_srs.ImportFromEPSG(32760)
target_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

transform = osr.CoordinateTransformation(
    source_srs, target_srs
)

# Reverse transformation: UTM Zone 60S to WGS84
utm_srs = osr.SpatialReference()
utm_srs.ImportFromEPSG(32760)
utm_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

geo_srs = osr.SpatialReference()
geo_srs.ImportFromEPSG(4326)
geo_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

# Anti-Meridian - UTM Zone 60S (EPSG:32760)

# All reference coordinates are Float64.
utm_minx = numpy.float64(818120.12345678901)
utm_maxx = numpy.float64(824570.12345678901)

utm_miny = numpy.float64(8312700.12345678901)
utm_maxy = numpy.float64(8317100.12345678901)

# Shared boundary
shared_x = numpy.float64(821345.12345678901)

# Grid dimensions
nx = 4
ny = 5

# Tile A: Western half
grid_a_32 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_a_64 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)

# Tile B: Eastern half
grid_b_32 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_b_64 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)
compare_tile_boundaries(
    grid_a_32, grid_b_32,
    "ALASKA - FLOAT32"
)

compare_tile_boundaries(
    grid_a_64, grid_b_64,
    "ALASKA - FLOAT64"
)

grid_geo_a = get_geographic_bounds(
    grid_a_64, reverse_transform
)

grid_geo_b = get_geographic_bounds(
    grid_b_64, reverse_transform
)

print("Tile A geographic bounds:", grid_geo_a)
print("Tile B geographic bounds:", grid_geo_b)
analyze_float_precision(shared_x, "SHARED EASTING")
analyze_float_precision(utm_minx, "MINIMUM EASTING")
analyze_float_precision(utm_maxx, "MAXIMUM EASTING")
analyze_float_precision(shared_x, "SHARED EASTING")

analyze_float_precision(utm_miny, "MINIMUM NORTHING")
analyze_float_precision(utm_maxy, "MAXIMUM NORTHING")
speed = numpy.array([
    [0.80, 1.40, 2.40],
    [0.95, 1.65, 2.95],
    [0.80, 1.40, 2.80],
    [0.80, 1.40, 0.80]
])

direction = numpy.array([
    [10.0,  60.0,  60.0],
    [190.0, 240.0,  60.0],
    [10.0,  60.0,  60.0],
    [190.0, 240.0,  60.0]
])

datetime_forecast_issuance = datetime.datetime(2026, 12, 2, 12, 0, 0)
datetime_interval = datetime.timedelta(seconds=60)

# Example metadata
metadata = {
    'horizontalCRS': 32760,
    'geographicIdentifier': 'RegionName',
    'speedUncertainty': -1.0, # Default or Unknown values
    'directionUncertainty': -1.0, # Default or Unknown values
    'verticalUncertainty': -1.0, # Default or Unknown values
    'horizontalPositionUncertainty': -1.0, # Default or Unknown values
    'surfaceCurrentDepth': 0,
    'depthTypeIndex': 1, # 1:heightOrDepth
    'commonPointRule': 3, # 3:high
    'interpolationType': 10, # 10:discrete
    'dataDynamicity': 5, # 5:Hydrodynamic model forecast (F)
    'methodCurrentsProduct': 'Hydrodynamic_Model_Forecasts',
    'dateTimeOfFirstRecord': datetime_forecast_issuance,
    'verticalCS': 6498,
    'verticalDatumReference': 1,
    'verticalCoordinateBase': 2, # Only allowed valued 2:verticalDatum
    'verticalDatum': 48,   
    'datasetDeliveryInterval': 'PT6H',
    'issueDate': datetime_forecast_issuance,
    'issueTime': datetime_forecast_issuance
}

data_coding_format = 2

data_file = s111_2_0_1.utils.create_s111("111_noaa_antimeridian_adj_a_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_a_32, metadata, grid_geo_a)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_0_1.utils.create_s111("111_noaa_antimeridian_adj_b_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_b_32, metadata, grid_geo_b)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_antimeridian_adj_a_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_a_64, metadata, grid_geo_a)

s111_2_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_antimeridian_adj_b_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_b_64, metadata, grid_geo_b)

s111_2_1.utils.write_data_file(data_file)

'''
Test 4: Charleston UTM Zone 18N (EPSG:32618)
'''
# Source CRS
source_srs = osr.SpatialReference()
source_srs.ImportFromEPSG(4326)
source_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

# Target CRS: Zone 18N 
target_srs = osr.SpatialReference()
target_srs.ImportFromEPSG(32618)
target_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

transform = osr.CoordinateTransformation(
    source_srs, target_srs
)

# UTM Zone 18N  to Geographic WGS84
utm_srs = osr.SpatialReference()
utm_srs.ImportFromEPSG(32618)
utm_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

geo_srs = osr.SpatialReference()
geo_srs.ImportFromEPSG(4326)
geo_srs.SetAxisMappingStrategy(
    osr.OAMS_TRADITIONAL_GIS_ORDER
)

transform = osr.CoordinateTransformation(
    source_srs, target_srs
)
reverse_transform = osr.CoordinateTransformation(
    utm_srs, geo_srs
)

speed = numpy.array([
    [0.80, 1.40, 2.40, 0.80],
    [0.95, 1.65, 2.95, 0.95],
    [0.80, 1.40, 2.80, 0.80],
    [0.80, 1.40, 0.80, 0.80],
    [0.80, 1.40, 0.80, 0.80]
])

direction = numpy.array([
    [10.0,  60.0,  60.0, 10.0],
    [190.0, 240.0,  60.0, 190.0],
    [10.0,  60.0,  60.0, 10.0],
    [190.0, 240.0,  60.0, 190.0],
    [190.0, 240.0,  60.0, 190.0,]
])

# All reference coordinates are Float64.
utm_minx = numpy.float64(581376.38472915682)
utm_maxx = numpy.float64(586500.82719463851)

utm_miny = numpy.float64(3593000.59281736491)
utm_maxy = numpy.float64(3605000.19472856183)

# Shared boundary
shared_x = numpy.float64(583938.60596189767)

# Grid dimensions
nx = 4
ny = 5

# Tile A: Western half
grid_a_32 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_a_64 = make_projected_tile(
    utm_minx, shared_x,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)

# Tile B: Eastern half
grid_b_32 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float32
)

grid_b_64 = make_projected_tile(
    shared_x, utm_maxx,
    utm_miny, utm_maxy,
    nx, ny,
    numpy.float64
)
compare_tile_boundaries(
    grid_a_32, grid_b_32,
    "CHARLESTON  - FLOAT32"
)

compare_tile_boundaries(
    grid_a_64, grid_b_64,
    "CHARLESTON  - FLOAT64"
)

grid_geo_a = get_geographic_bounds(
    grid_a_64, reverse_transform
)

grid_geo_b = get_geographic_bounds(
    grid_b_64, reverse_transform
)

print("Tile A geographic bounds:", grid_geo_a)
print("Tile B geographic bounds:", grid_geo_b)
analyze_float_precision(shared_x, "SHARED EASTING")
analyze_float_precision(utm_minx, "MINIMUM EASTING")
analyze_float_precision(utm_maxx, "MAXIMUM EASTING")
analyze_float_precision(shared_x, "SHARED EASTING")

analyze_float_precision(utm_miny, "MINIMUM NORTHING")
analyze_float_precision(utm_maxy, "MAXIMUM NORTHING")

datetime_forecast_issuance = datetime.datetime(2026, 12, 2, 12, 0, 0)
datetime_interval = datetime.timedelta(seconds=60)

# Example metadata
metadata = {
    'horizontalCRS': 32618,
    'geographicIdentifier': 'RegionName',
    'speedUncertainty': -1.0, # Default or Unknown values
    'directionUncertainty': -1.0, # Default or Unknown values
    'verticalUncertainty': -1.0, # Default or Unknown values
    'horizontalPositionUncertainty': -1.0, # Default or Unknown values
    'surfaceCurrentDepth': 0,
    'depthTypeIndex': 1, # 1:heightOrDepth
    'commonPointRule': 3, # 3:high
    'interpolationType': 10, # 10:discrete
    'dataDynamicity': 5, # 5:Hydrodynamic model forecast (F)
    'methodCurrentsProduct': 'Hydrodynamic_Model_Forecasts',
    'dateTimeOfFirstRecord': datetime_forecast_issuance,
    'verticalCS': 6498,
    'verticalDatumReference': 1,
    'verticalCoordinateBase': 2, # Only allowed valued 2:verticalDatum
    'verticalDatum': 48,
    'datasetDeliveryInterval': 'PT6H',
    'issueDate': datetime_forecast_issuance,
    'issueTime': datetime_forecast_issuance
}

data_coding_format = 2

data_file = s111_2_0_1.utils.create_s111("111_noaa_precision_char_adj_a_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_a_32, metadata, grid_geo_a)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_0_1.utils.create_s111("111_noaa_precision_char_adj_b_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_32, data_series_time_002, data_coding_format)

s111_2_0_1.utils.update_metadata(data_file, grid_b_32, metadata, grid_geo_b)

s111_2_0_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_precision_char_adj_a_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_a_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_a_64, metadata, grid_geo_a)

s111_2_1.utils.write_data_file(data_file)

data_file = s111_2_1.utils.create_s111("111_noaa_precision_char_adj_b_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed, direction, data_file, grid_b_64, data_series_time_002, data_coding_format)

s111_2_1.utils.update_metadata(data_file, grid_b_64, metadata, grid_geo_b)

s111_2_1.utils.write_data_file(data_file)

'''
Test 5: Charleston DCF3 Test
'''
def random_sc_values(x, y, rng):
    """Generate random current speeds below 4 knots with a consistent direction."""
    speed = rng.uniform(0.1, 3.9, size=numpy.asarray(x).shape)
    direction = numpy.full(numpy.asarray(x).shape, 315.0, dtype=numpy.float64)

    return numpy.round(speed, 2), direction

def to_geographic(x, y, epsg):
    source, target = osr.SpatialReference(), osr.SpatialReference()
    source.ImportFromEPSG(epsg)
    target.ImportFromEPSG(4326)
    for srs in (source, target):
        srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)  # x/longitude first
    points = osr.CoordinateTransformation(source, target).TransformPoints(numpy.column_stack([x, y]).tolist())
    lonlat = numpy.array(points)
    return lonlat[:, 0], lonlat[:, 1]

def set_numpy_precision(value, direction, dtype):
    """ value as numpy type, rounded down (direction -1) or up (+1) instead of to nearest """
    valueConv = float(dtype(value))
    if direction < 0 and valueConv > value:
        valueConv = numpy.nextafter(valueConv, dtype(numpy.inf))
    elif direction > 0 and valueConv < value:
        valueConv = numpy.nextafter(valueConv, dtype(numpy.inf))
    return valueConv

def compare_coordinates(x64, y64, x32, y32):
    dx = x32.astype(numpy.float64) - x64
    dy = y32.astype(numpy.float64) - y64

    print("\nDCF3 Node Coordinate Precision Comparison")
    print("=" * 55)

    for name, error in (("X", dx), ("Y", dy)):
        print(f"\n{name} coordinates:")
        print(f"  Maximum error: {numpy.max(numpy.abs(error)):.9f} m")
        print(f"  Mean error:    {numpy.mean(numpy.abs(error)):.9f} m")
        print(f"  RMS error:     {numpy.sqrt(numpy.mean(error**2)):.9f} m")
        print(f"  Changed nodes: {numpy.count_nonzero(error)} / {error.size}")

def analyze_hdf5_size(filename):
    print("\n" + "=" * 60)
    print(f"HDF5 STORAGE: {filename}")
    print("=" * 60)

    with h5py.File(filename, "r") as f:
        datasets = []

        def inspect(name, obj):
            if isinstance(obj, h5py.Dataset):
                storage = obj.id.get_storage_size()
                datasets.append((name, obj, storage))

        f.visititems(inspect)

        for name, ds, storage in datasets:
            if "positioning" in name.lower() or "geometryvalues" in name.lower():
                print(f"\nDataset: {name}")
                print(f"  Shape: {ds.shape}")
                print(f"  Dtype: {ds.dtype}")
                print(f"  Itemsize: {ds.dtype.itemsize} bytes")
                print(f"  Logical size: {ds.size * ds.dtype.itemsize:,} bytes")
                print(f"  Stored size: {storage:,} bytes")

    total = os.path.getsize(filename)

    print(f"\nTotal file size: {total:,} bytes")
    print(f"Total file size: {total / (1024 ** 2):.3f} MiB")

    return total

def root_bounds_from_nodes(x, y, epsg, dtype):
    lon, lat = to_geographic(x, y, epsg)
    return {"westBoundLongitude": set_numpy_precision(lon.min(), -1, dtype), 
            "eastBoundLongitude": set_numpy_precision(lon.max(), 1, dtype),
            "southBoundLatitude": set_numpy_precision(lat.min(), -1, dtype), 
            "northBoundLatitude": set_numpy_precision(lat.max(), 1, dtype)}

with open("./s100py/tests/s111/dcf3_polygon.json", "r") as f:
    polygon64 = numpy.array(json.load(f), dtype=numpy.float64)

with open("./s100py/tests/s111/dcf3_polygon.json", "r") as f:
    polygon32 = numpy.array(json.load(f), dtype=numpy.float32)


# Float64 coordinates
x64 = polygon64[:, 0]
y64 = polygon64[:, 1]

# Float32 coordinates
x32 = polygon32[:, 0]
y32 = polygon32[:, 1]

root_bounds_64 = root_bounds_from_nodes(x64, y64, 32617, numpy.float64)
root_bounds_32 = root_bounds_from_nodes(x32, y32, 32617, numpy.float32)

polygon64 = numpy.asarray(polygon64, dtype=numpy.float64)
polygon32 = numpy.asarray(polygon32, dtype=numpy.float32)

rng = numpy.random.default_rng(42)
speed_64, direction_64 = random_sc_values(x64, y64, rng=rng)

speed_32 = speed_64.copy()
direction_32 = direction_64.copy()

# Build corresponding grids
grid64 = {
    "longitude": x64,
    "latitude": y64,
    "nodes": x64.size,
    "minx": x64.min(),
    "maxx": x64.max(),
    "miny": y64.min(),
    "maxy": y64.max()
}

grid32 = {
    "longitude": x32,
    "latitude": y32,
    "nodes": x32.size,
    "minx": x32.min(),
    "maxx": x32.max(),
    "miny": y32.min(),
    "maxy": y32.max()
}

datetime_forecast_issuance = datetime.datetime(2026, 12, 2, 12, 0, 0)
datetime_interval = datetime.timedelta(seconds=60)

# Example metadata
metadata = {
    'horizontalCRS': 32617,
    'geographicIdentifier': 'RegionName',
    'speedUncertainty': -1.0, # Default or Unknown values
    'directionUncertainty': -1.0, # Default or Unknown values
    'verticalUncertainty': -1.0, # Default or Unknown values
    'horizontalPositionUncertainty': -1.0, # Default or Unknown values
    'surfaceCurrentDepth': 0,
    'depthTypeIndex': 1, # 1:heightOrDepth
    'commonPointRule': 3, # 3:high
    'interpolationType': 10, # 10:discrete
    'dataDynamicity': 5, # 5:Hydrodynamic model forecast (F)
    'methodCurrentsProduct': 'Hydrodynamic_Model_Forecasts',
    'dateTimeOfFirstRecord': datetime_forecast_issuance,
    'verticalCS': 6498,
    'verticalDatumReference': 1,
    'verticalCoordinateBase': 2, # Only allowed valued 2:verticalDatum
    'verticalDatum': 48,
    'datasetDeliveryInterval': 'PT6H',
    'issueDate': datetime_forecast_issuance,
    'issueTime': datetime_forecast_issuance
}

data_coding_format = 3

data_file = s111_2_1.utils.create_s111("SC_DCF3_64bit.h5", data_coding_format)
s111_2_1.utils.add_surface_current_instance(data_file)
s111_2_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed_64, direction_64, data_file, grid64, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_1.utils.add_data_from_arrays(speed_64, direction_64, data_file, grid64, data_series_time_002, data_coding_format)
s111_2_1.utils.update_metadata(data_file, grid64, metadata, root_bounds_64)
s111_2_1.utils.write_data_file(data_file)
data_file.close()


data_file = s111_2_0_1.utils.create_s111("SC_DCF3_32bit.h5", data_coding_format)
s111_2_0_1.utils.add_surface_current_instance(data_file)
s111_2_0_1.utils.add_metadata(metadata, data_file)

data_series_time_001 = datetime_forecast_issuance + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed_32, direction_32, data_file, grid32, data_series_time_001, data_coding_format)
data_series_time_002 = data_series_time_001 + datetime.timedelta(hours=1)
s111_2_0_1.utils.add_data_from_arrays(speed_32, direction_32, data_file, grid32, data_series_time_002, data_coding_format)
s111_2_0_1.utils.update_metadata(data_file, grid32, metadata, root_bounds_32)
s111_2_0_1.utils.write_data_file(data_file)
data_file.close()

compare_coordinates(x64, y64, x32, y32)

size64 = analyze_hdf5_size("SC_DCF3_64bit.h5")
size32 = analyze_hdf5_size("SC_DCF3_32bit.h5")

print("\n" + "=" * 60)
print("FILE SIZE COMPARISON")
print("=" * 60)

print(f"Float64: {size64 / 1024**2:.3f} MiB")
print(f"Float32: {size32 / 1024**2:.3f} MiB")

saving = size64 - size32

print(f"Difference: {saving / 1024**2:.3f} MiB")
print(f"Reduction: {saving / size64 * 100:.2f}%")