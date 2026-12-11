# Khai báo tham số dùng chung: toạ độ, tốc độ mặc định, thông số hiển thị

# 1. MAP DOWNLOAD SETTINGS

# Tọa độ trung tâm khu vực Nha Trang
MAP_CENTER = (12.268731, 109.202583)

# Kích thước vùng tải dữ liệu (mét)
MAP_DOWNLOAD_DISTANCE_M = 2000.0


# 2. ROAD SPEED SETTINGS

# Tốc độ ước tính theo loại đường (km/h)
HIGHWAY_SPEEDS_KPH = {
    "primary": 50,
    "secondary": 40,
    "tertiary": 40,
    "residential": 30,
    "unclassified": 30,
    "primary_link": 30,
    "tertiary_link": 25
}

# Tốc độ mặc định nếu không xác định được loại đường
FALLBACK_SPEED_KPH = 30

# Tốc độ tối đa
MAX_SPEED_KPH = 60.0

# 3. GRAPH VISUALIZATION SETTINGS

# Kích thước hình ảnh
GRAPH_FIGSIZE = (14, 14)

# Màu nền
GRAPH_BACKGROUND_COLOR = "#FFFFFF"

# Màu các nút giao thông
GRAPH_NODE_COLOR = "#E45756"

# Kích thước nút
GRAPH_NODE_SIZE = 8

# Màu các cạnh giao thông
GRAPH_EDGE_COLOR = "#4C78A8"

# Độ dày đường
GRAPH_EDGE_WIDTH = 0.7

# Độ trong suốt của đường
GRAPH_EDGE_ALPHA = 0.85

# Độ phân giải hình ảnh
GRAPH_DPI = 300


# 4. GRAPH

# Thuộc tính cạnh
REQUIRED_EDGE_ATTRIBUTES = [
    "travel_time",
    "length",
    "speed_kph"
]

# Thuộc tính dùng làm trọng số tìm đường
ROUTE_WEIGHT_ATTRIBUTE = "travel_time"