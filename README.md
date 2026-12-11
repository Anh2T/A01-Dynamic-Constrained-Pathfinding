# A01 - Dynamic Constrained Pathfinding

**Tên đề tài:** Tìm đường có ràng buộc trên mạng giao thông biến động.  
**Môn học:** Đề án cơ sở ngành.  
**Ngôn ngữ lập trình:** Python.  
**Trạng thái:** Đang phát triển.

## 1. Giới thiệu

Dự án nghiên cứu và xây dựng hệ thống tìm đường có ràng buộc trên mạng giao thông biến động.  
Mạng giao thông được mô hình hóa thành đồ thị có hướng, trong đó các nút biểu diễn vị trí giao thông và các cạnh biểu diễn những đoạn đường kết nối.  
Mỗi cạnh có các thuộc tính như chiều dài, thời gian di chuyển và trạng thái lưu thông. Khi xảy ra ùn tắc hoặc đóng đường, trọng số và trạng thái của các cạnh có thể thay đổi.  
Hệ thống hướng đến việc tìm tuyến đường có thời gian di chuyển nhỏ nhất, đồng thời đáp ứng các ràng buộc được thiết lập.

## 2. Mục tiêu

- Xây dựng mô hình mạng giao thông dưới dạng đồ thị có trọng số.
- Nghiên cứu và triển khai các thuật toán tìm đường như Dijkstra và A\*.
- Xây dựng phương pháp tìm đường đáp ứng giới hạn chiều dài và loại bỏ các đoạn đường bị đóng.
- Xử lý sự thay đổi của mạng giao thông khi xảy ra ùn tắc hoặc sự cố.
- So sánh hiệu quả của các thuật toán thông qua thực nghiệm.
- Hiển thị kết quả tìm đường trên bản đồ trực quan.

## 3. Phạm vi

- Khu vực thử nghiệm: Một khu vực giới hạn tại thành phố Nha Trang.
- Dữ liệu bản đồ: OpenStreetMap.
- Mạng giao thông: Đồ thị có hướng, có trọng số.
- Hàm mục tiêu: Tối thiểu hóa thời gian di chuyển.
- Ràng buộc:
  - Tổng chiều dài tuyến đường không vượt giới hạn cho phép.
  - Không đi qua những đoạn đường bị đóng.
  - Bắt buộc đi qua một số điểm trung gian.
- Biến động giao thông: Mô phỏng ùn tắc và sự cố bằng cách cập nhật trọng số hoặc trạng thái của các cạnh.

Phiên bản đầu tiên sử dụng dữ liệu biến động mô phỏng, chưa triển khai hệ thống thu thập giao thông thời gian thực.

## 4. Công nghệ sử dụng

| Công nghệ     | Vai trò                           |
| ------------- | --------------------------------- |
| Python        | Ngôn ngữ lập trình chính          |
| OpenStreetMap | Nguồn dữ liệu bản đồ              |
| OSMnx         | Thu thập và xử lý mạng đường      |
| NetworkX      | Xây dựng và thao tác với đồ thị   |
| NumPy, Pandas | Xử lý dữ liệu                     |
| Matplotlib    | Trực quan hóa kết quả thực nghiệm |
| Folium        | Hiển thị bản đồ và tuyến đường    |
| Streamlit     | Xây dựng giao diện người dùng     |
| Git, GitHub   | Quản lý mã nguồn                  |

## 5. Cấu trúc dự án

A01-Dynamic-Constrained-Pathfinding/  
│  
├── config/ # Cấu hình dự án  
├── data/ # Dữ liệu bản đồ và kịch bản  
├── src/ # Mã nguồn xử lý chính  
├── app/ # Giao diện người dùng  
├── tests/ # Kiểm thử chương trình  
├── experiments/ # Thực nghiệm thuật toán  
├── docs/ # Tài liệu và báo cáo  
├── outputs/ # Lưu kết quả, bản đồ và hình ảnh  
├── scripts/ # Chứa các chương trình chạy từng giai đoạn  
│  
├── README.md  
├── requirements.txt  
├── .gitattributes  
└── .gitignore

## 6. Cài đặt và thiết lập môi trường

### 6.1 Clone repository

git clone https://github.com/Anh2T/A01-Dynamic-Constrained-Pathfinding.git  
cd A01-Dynamic-Constrained-Pathfinding

### 6.2 Tạo môi trường anaconda và kích hoạt

conda create --name your_env python=3.13  
conda activate your_env

### 6.3 Cài đặt các thư viện trong dự án

python -m pip install -r requirements.txt

## 7. Kiểm thử và thực nghiệm

Chạy các lệnh sau tại thư mục gốc dự án sau khi kích hoạt môi trường Conda và cài đặt `requirements.txt`.

### 7.1. Tổng kiểm thử

```powershell
python -m compileall src/route_planner tests experiments
python -m tests.run_all_tests
```

### 7.2. Thực nghiệm so sánh Dijkstra và A\*

```powershell
python -m experiments.run_routing_benchmark --pairs 10 --repeats 15 --seed 42
```

Kết quả bảng được lưu trong `outputs/tables/`, biểu đồ được lưu trong `outputs/figures/`. Phương pháp thực nghiệm và điều kiện nghiệm thu được ghi tại `docs/stage_3.8_3.9_completion.md`.
