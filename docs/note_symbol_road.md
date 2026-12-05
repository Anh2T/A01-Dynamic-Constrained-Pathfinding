# Bảng ghi chú các kí hiệu trong file "nt_road_network.graphml"

|  ID   | Thuộc tính     | Ý nghĩa                                                                    |
| :---: | :------------- | :------------------------------------------------------------------------- |
| `d0`  | `created_date` | Ngày tạo đồ thị (Graph)                                                    |
| `d1`  | `created_with` | Công cụ hoặc phiên bản thư viện tạo đồ thị (ví dụ: OSMnx)                  |
| `d2`  | `crs`          | Hệ quy chiếu tọa độ (Coordinate Reference System) của đồ thị               |
| `d3`  | `simplified`   | Trạng thái đồ thị đã được đơn giản hóa cấu trúc hay chưa                   |
| `d4`  | `y`            | Tọa độ vĩ độ (Latitude) của nút (Node)                                     |
| `d5`  | `x`            | Tọa độ kinh độ (Longitude) của nút (Node)                                  |
| `d6`  | `street_count` | Số lượng đoạn đường giao nhau tại nút (Node) này                           |
| `d7`  | `highway`      | Loại nút giao thông trên OSM (ví dụ: `traffic_signals`, `crossing`)        |
| `d8`  | `osmid`        | ID định danh của đoạn đường trên OpenStreetMap                             |
| `d9`  | `highway`      | Phân loại cấp đường (ví dụ: `residential`, `primary`, `tertiary`)          |
| `d10` | `name`         | Tên đường (nếu có)                                                         |
| `d11` | `oneway`       | Xác định đường một chiều hay hai chiều                                     |
| `d12` | `reversed`     | Đánh dấu cạnh (Edge) có bị đảo ngược chiều so với dữ liệu gốc OSM không    |
| `d13` | `length`       | Chiều dài của đoạn đường (đơn vị mét)                                      |
| `d14` | `lanes`        | Số làn đường (nếu có)                                                      |
| `d15` | `ref`          | Mã số hiệu tuyến đường (ví dụ: `QL1A`, `DT723`)                            |
| `d16` | `bridge`       | Thông tin xác định đoạn đường có phải là cầu hay không                     |
| `d17` | `geometry`     | Dữ liệu hình học (tọa độ chuỗi điểm LineString) mô tả hình dáng đoạn đường |
| `d18` | `junction`     | Thông tin loại nút giao đặc biệt (ví dụ: `roundabout` - vòng xuyến)        |
| `d19` | `maxspeed`     | Tốc độ tối đa cho phép trên đoạn đường (nếu có)                            |
| `d20` | `width`        | Chiều rộng của đoạn đường (nếu có)                                         |
| `d21` | `access`       | Quyền hạn hoặc giới hạn tiếp cận phương tiện trên đường                    |
