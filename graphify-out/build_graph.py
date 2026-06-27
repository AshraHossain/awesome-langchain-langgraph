import sys, json
from pathlib import Path
import networkx as nx
from itertools import combinations

# Load AST extraction as our primary graph
ast = json.loads(Path('.graphify_ast.json').read_text())
extraction = ast

# Build NetworkX graph
G = nx.DiGraph()

# Add nodes
for node in extraction.get('nodes', []):
    G.add_node(node['id'], **node)

# Add edges
for edge in extraction.get('edges', []):
    G.add_edge(edge['source'], edge['target'], **edge)

print(f'Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges')

# Simple community detection (Louvain algorithm if available, else greedy)
try:
    import community.best_partition as best_partition
    partitions = best_partition(G.to_undirected())
    communities = {}
    for node, comm_id in partitions.items():
        if comm_id not in communities:
            communities[comm_id] = []
        communities[comm_id].append(node)
except:
    # Fallback: group by connected components
    undirected = G.to_undirected()
    communities = {}
    for i, component in enumerate(nx.connected_components(undirected)):
        communities[i] = list(component)

print(f'Communities: {len(communities)}')

# Save for further processing
Path('.graphify_graph.json').write_text(json.dumps({
    'nodes': G.number_of_nodes(),
    'edges': G.number_of_edges(),
    'communities': {str(k): v for k, v in communities.items()}
}, indent=2))

# Create NetworkX JSON format for export
nx_data = nx.node_link_data(G)
Path('graph.json').write_text(json.dumps(nx_data, indent=2))

print(f'Graph exported to graph.json')
