from src.route_planner.graph.graph_analyzer import load_road_network, analyze_graph

def main():
    print("Stating graph analysis...")

    graph = load_road_network()

    print("Road network loaded successfully!")

    analyze_graph(graph)

    print("\nGraph analysis completed!")

if __name__ == "__main__":
    main()