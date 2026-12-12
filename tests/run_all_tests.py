from tests.test_algorithm_correctness import main as test_algorithm_correctness
from tests.test_routing import main as test_basic_routing
from tests.test_constrained_routing import main as test_constrained_routing
from tests.test_traffic_updates import main as test_traffic_updates
from tests.test_route_service import main as test_route_service


def main() -> None:
    test_suites = (
        ("Tính đúng đắn thuật toán", test_algorithm_correctness),
        ("Tìm đường cơ bản", test_basic_routing),
        ("Tìm đường có ràng buộc", test_constrained_routing),
        ("Cập nhật mạng giao thông", test_traffic_updates),
        ("Dịch vụ tìm đường tích hợp", test_route_service),
    )

    print("========== TỔNG KIỂM THỬ TOÀN HỆ THỐNG ==========")
    for suite_name, run_suite in test_suites:
        print(f"\n========== {suite_name.upper()} ==========")
        run_suite()
        print(f"Hoàn thành: {suite_name}.")

    print("\nTẤT CẢ BỘ KIỂM THỬ ĐÃ HOÀN THÀNH.")


if __name__ == "__main__":
    main()