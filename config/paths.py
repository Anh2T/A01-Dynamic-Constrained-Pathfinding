# Khai báo đường dẫn thư mục và tệp dữ liệu
from pathlib import Path

# 1. PROJECT ROOT
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 2. DATA DIRECTORIES
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SCENARIOS_DATA_DIR = DATA_DIR / "scenarios"

# 3. OUTPUT DIRECTORIES
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
MAPS_DIR = OUTPUTS_DIR / "maps"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"

# 4. DATA FILE
# Dữ liệu mạng giao thông ban đầu
RAW_GRAPH_FILE = (RAW_DATA_DIR / "nt_road_network.graphml")

# Dữ liệu sau khi bổ sung trọng số giao thông
WEIGHTED_GRAPH_FILE = (PROCESSED_DATA_DIR / "nt_road_network_weighted.graphml")

# Dữ liệu sau khi tiền xử lý
PROCESSED_GRAPH_FILE = (PROCESSED_DATA_DIR / "nt_road_network_processed.graphml")

# 5. FILE OUTPUT
ROAD_NETWORK_MAP_FILE = (MAPS_DIR / "nt_road_network.png")

# 6. CREATE PROJECT DIRECTORIES
def ensure_project_directories() -> None:
    directories = [
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        SCENARIOS_DATA_DIR,
        MAPS_DIR,
        FIGURES_DIR,
        TABLES_DIR
    ]

    for directory in directories:
        directory.mkdir(
            parents=True,
            exist_ok=True
        )