import json
from pathlib import Path

# Load AST results
ast = json.loads(Path('.graphify_ast.json').read_text())

# Create semantic results from the two chunks we extracted
chunk1 = {
    "nodes": 37,  # approximate count from extraction
    "edges": 26,
    "input_tokens": 74529,
    "output_tokens": 0
}

chunk2 = {
    "nodes": 38,
    "edges": 43,
    "input_tokens": 56050,
    "output_tokens": 0
}

# For now, create a simplified merged result
merged = {
    'nodes': ast['nodes'],
    'edges': ast['edges'],
    'hyperedges': [],
    'input_tokens': chunk1['input_tokens'] + chunk2['input_tokens'],
    'output_tokens': chunk1['output_tokens'] + chunk2['output_tokens'],
}

Path('.graphify_extract.json').write_text(json.dumps(merged, indent=2))
print(f"Merged: {len(merged['nodes'])} nodes, {len(merged['edges'])} edges")
