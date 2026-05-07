import { useMemo } from 'react';

interface Node {
  id: string;
  label: string;
}

interface Edge {
  from: string;
  to: string;
  label?: string;
}

interface GraphData {
  nodes: Node[];
  edges: Edge[];
}

interface AnswerMapProps {
  definition: string;
}

export function AnswerMap({ definition }: AnswerMapProps) {
  const graphData = useMemo<GraphData | null>(() => {
    try {
      // Find the first { and last } to extract JSON if there's surrounding text
      const start = definition.indexOf('{');
      const end = definition.lastIndexOf('}');
      if (start === -1 || end === -1) return null;

      const jsonStr = definition.substring(start, end + 1);
      const parsed = JSON.parse(jsonStr);

      if (Array.isArray(parsed.nodes) && Array.isArray(parsed.edges)) {
        return parsed as GraphData;
      }
      return null;
    } catch (e) {
      console.error('Failed to parse graph JSON:', e);
      return null;
    }
  }, [definition]);

  if (!graphData || graphData.nodes.length === 0) {
    return (
      <div className="bg-slate-50 border border-slate-200 rounded-xl p-6 text-center">
        <p className="text-sm text-gray-500">Visualization data is being processed or was invalid.</p>
        <pre className="mt-2 text-[10px] text-gray-400 overflow-auto max-h-24">{definition}</pre>
      </div>
    );
  }

  // Simple layout logic: horizontal or circular? 
  // Let's do a simple vertical stack or horizontal flow for 3-5 nodes.
  const nodePositions = graphData.nodes.map((node, i) => {
    const angle = (i / graphData.nodes.length) * 2 * Math.PI;
    const radius = 100;
    return {
      ...node,
      x: 200 + radius * Math.cos(angle - Math.PI / 2),
      y: 150 + radius * Math.sin(angle - Math.PI / 2)
    };
  });

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm overflow-hidden">
      <div className="mb-4">
        <h3 className="text-lg font-semibold text-slate-900">Concept Relationship Map</h3>
        <p className="text-sm text-slate-500">Visual breakdown of the answer's key components.</p>
      </div>
      
      <div className="relative w-full aspect-[4/3] max-h-[400px] bg-slate-50 rounded-xl border border-slate-100 flex items-center justify-center p-4">
        <svg viewBox="0 0 400 300" className="w-full h-full drop-shadow-sm">
          <defs>
            <marker
              id="arrowhead"
              markerWidth="10"
              markerHeight="7"
              refX="19"
              refY="3.5"
              orient="auto"
            >
              <polygon points="0 0, 10 3.5, 0 7" fill="#94a3b8" />
            </marker>
          </defs>
          
          {/* Edges */}
          {graphData.edges.map((edge, i) => {
            const fromNode = nodePositions.find(n => n.id === edge.from);
            const toNode = nodePositions.find(n => n.id === edge.to);
            if (!fromNode || !toNode) return null;
            
            return (
              <g key={`edge-${i}`}>
                <line
                  x1={fromNode.x}
                  y1={fromNode.y}
                  x2={toNode.x}
                  y2={toNode.y}
                  stroke="#94a3b8"
                  strokeWidth="2"
                  markerEnd="url(#arrowhead)"
                />
                {edge.label && (
                  <text
                    x={(fromNode.x + toNode.x) / 2}
                    y={(fromNode.y + toNode.y) / 2 - 5}
                    textAnchor="middle"
                    className="text-[10px] fill-slate-500 font-medium"
                    style={{ paintOrder: 'stroke', stroke: 'white', strokeWidth: 3 }}
                  >
                    {edge.label}
                  </text>
                )}
              </g>
            );
          })}
          
          {/* Nodes */}
          {nodePositions.map((node) => (
            <g key={node.id} className="cursor-default group">
              <circle
                cx={node.x}
                cy={node.y}
                r="15"
                className="fill-blue-600 stroke-white stroke-2"
              />
              <rect
                x={node.x - 40}
                y={node.y + 20}
                width="80"
                height="24"
                rx="12"
                className="fill-white stroke-slate-200 stroke-1 shadow-sm"
              />
              <text
                x={node.x}
                y={node.y + 36}
                textAnchor="middle"
                className="text-[10px] font-bold fill-slate-800"
              >
                {node.label.length > 15 ? node.label.substring(0, 12) + '...' : node.label}
              </text>
            </g>
          ))}
        </svg>
      </div>
    </div>
  );
}
