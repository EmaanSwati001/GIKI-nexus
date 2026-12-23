import React, { useState, useEffect, useRef, useCallback } from 'react';
import { PageHeader } from '../components/ui/Page';
import { useSearchParams, Link } from 'react-router-dom';
import {
  Share2,
  Search,
  ZoomIn,
  ZoomOut,
  Maximize2,
  RefreshCw,
  Info,
  ChevronRight,
  ExternalLink,
  Layers,
  Sparkles,
  X,
} from 'lucide-react';
import { getGraphStats, getEntitySubgraph } from '../services/api';
import { GraphData, GraphNode, GraphEdge, GraphStats } from '../types';
import Badge from '../components/ui/Badge';
import LoadingSpinner from '../components/ui/LoadingSpinner';

const NODE_COLORS: Record<string, { bg: string; border: string; text: string }> = {
  course: { bg: '#0284c7', border: '#0369a1', text: '#ffffff' },
  faculty: { bg: '#0d9488', border: '#0f766e', text: '#ffffff' },
  research_area: { bg: '#9333ea', border: '#7e22ce', text: '#ffffff' },
  unit: { bg: '#4f46e5', border: '#4338ca', text: '#ffffff' },
  program: { bg: '#d97706', border: '#b45309', text: '#ffffff' },
  publication: { bg: '#e11d48', border: '#be123c', text: '#ffffff' },
  coursehub_resource: { bg: '#0ea5e9', border: '#0284c7', text: '#ffffff' },
};

const NODE_LABELS: Record<string, string> = {
  course: 'Course',
  faculty: 'Faculty Member',
  research_area: 'Research Area',
  unit: 'Academic Unit',
  program: 'Degree Program',
  publication: 'Publication',
  coursehub_resource: 'CourseHub Resource',
};

const ENTITY_TYPE_ALIASES: Record<string, string> = {
  academicunit: 'unit',
  facultymember: 'faculty',
  researcharea: 'research_area',
  coursehubresource: 'coursehub_resource',
  coursehubinstructorlink: 'coursehub_link',
};

function getCanonicalNodeKind(node: GraphNode): string {
  const prefix = node.id.includes(':') ? node.id.split(':')[0].toLowerCase() : '';
  if (prefix && NODE_COLORS[prefix]) return prefix;
  const raw = (node.entity_type || node.type || 'entity').toLowerCase();
  return ENTITY_TYPE_ALIASES[raw] || raw;
}

export const KnowledgeGraphPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialType = searchParams.get('entity') || 'course';
  const initialId = searchParams.get('id') || 'CS112';

  const [stats, setStats] = useState<GraphStats | null>(null);
  const [entityType, setEntityType] = useState(initialType);
  const [entityId, setEntityId] = useState(initialId);
  const [depth, setDepth] = useState<number>(1);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Canvas State: Pan & Zoom
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [zoom, setZoom] = useState(1.0);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const isDraggingRef = useRef(false);
  const dragMovedRef = useRef(false);
  const dragStartRef = useRef({ x: 0, y: 0 });
  const dragDownPosRef = useRef({ x: 0, y: 0 });

  // Load Graph Stats
  useEffect(() => {
    getGraphStats()
      .then(setStats)
      .catch((err) => console.error('Failed to load graph stats', err));
  }, []);

  // Fetch Subgraph
  const loadSubgraph = async (type: string, id: string, d: number) => {
    if (!id.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await getEntitySubgraph(type, id.trim(), d);
      const rawNodes = data.nodes || [];
      const rawEdges = data.edges || [];
      const targetId = `${type}:${id.trim()}`.toLowerCase();
      const centerNode =
        rawNodes.find((n) => n.is_center) ||
        rawNodes.find((n) => n.id.toLowerCase() === targetId) ||
        rawNodes[0];

      let nodes: GraphNode[] = [];
      let maxRadius = 200;

      if (centerNode) {
        const hop1Ids = new Set<string>();
        rawEdges.forEach((e) => {
          if (e.source === centerNode.id && e.target !== centerNode.id) hop1Ids.add(e.target);
          if (e.target === centerNode.id && e.source !== centerNode.id) hop1Ids.add(e.source);
        });

        const hop1 = rawNodes.filter((n) => n.id !== centerNode.id && hop1Ids.has(n.id));
        const hop2 = rawNodes.filter((n) => n.id !== centerNode.id && !hop1Ids.has(n.id));

        const ring1Base = hop1.length <= 1 ? 180 : Math.max(195, Math.min(340, (hop1.length * 105) / (2 * Math.PI)));
        const ring2Base =
          hop2.length === 0
            ? ring1Base
            : ring1Base + Math.max(155, Math.min(260, (hop2.length * 95) / (2 * Math.PI)));

        const placeRing = (ring: GraphNode[], baseRadius: number, stagger: number, phaseOffset: number) =>
          ring.map((node, idx) => {
            const angle = (2 * Math.PI * idx) / Math.max(1, ring.length) + phaseOffset;
            const r = ring.length > 9 ? baseRadius + (idx % 2 === 0 ? stagger : -stagger) : baseRadius;
            maxRadius = Math.max(maxRadius, r);
            return {
              ...node,
              x: Math.cos(angle) * r,
              y: Math.sin(angle) * r,
            };
          });

        nodes = [
          { ...centerNode, x: 0, y: 0 },
          ...placeRing(hop1, ring1Base, 34, -Math.PI / 2),
          ...placeRing(hop2, ring2Base, 28, -Math.PI / 2 + Math.PI / Math.max(2, hop2.length)),
        ];
      }

      const fitZoom = Math.max(0.42, Math.min(1.0, 225 / Math.max(225, maxRadius + 55)));
      setGraphData({ nodes, edges: rawEdges });
      setSelectedNode(nodes[0] || null);
      setPan({ x: 0, y: 0 });
      setZoom(fitZoom);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch subgraph for entity');
      setGraphData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (entityId) {
      loadSubgraph(entityType, entityId, depth);
    }
  }, [entityType, entityId, depth]);

  // Render Canvas
  const drawGraph = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Handle high DPI displays
    const dpr = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;

    if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
      canvas.width = width * dpr;
      canvas.height = height * dpr;
    }

    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, width, height);

    // Apply Pan and Zoom centered
    const centerX = width / 2 + pan.x;
    const centerY = height / 2 + pan.y;

    ctx.translate(centerX, centerY);
    ctx.scale(zoom, zoom);

    // Draw Subtle Grid
    ctx.strokeStyle = '#f1f5f9';
    ctx.lineWidth = 1 / zoom;
    const gridSize = 40;
    const minX = -width / (2 * zoom) - pan.x / zoom;
    const maxX = width / (2 * zoom) - pan.x / zoom;
    const minY = -height / (2 * zoom) - pan.y / zoom;
    const maxY = height / (2 * zoom) - pan.y / zoom;

    ctx.beginPath();
    for (let x = Math.floor(minX / gridSize) * gridSize; x < maxX; x += gridSize) {
      ctx.moveTo(x, minY);
      ctx.lineTo(x, maxY);
    }
    for (let y = Math.floor(minY / gridSize) * gridSize; y < maxY; y += gridSize) {
      ctx.moveTo(minX, y);
      ctx.lineTo(maxX, y);
    }
    ctx.stroke();

    if (!graphData || !graphData.nodes || graphData.nodes.length === 0) {
      ctx.restore();
      return;
    }

    // Node lookup map
    const nodeMap = new Map<string, GraphNode>();
    graphData.nodes.forEach((n) => nodeMap.set(n.id, n));

    // Draw Edges
    const edgesList = graphData.edges || [];
    const showAllEdgeLabels = edgesList.length <= 6;

    edgesList.forEach((edge) => {
      const source = nodeMap.get(edge.source);
      const target = nodeMap.get(edge.target);
      if (!source || !target) return;

      const sx = source.x || 0;
      const sy = source.y || 0;
      const tx = target.x || 0;
      const ty = target.y || 0;
      const isHighlighted =
        !!selectedNode && (edge.source === selectedNode.id || edge.target === selectedNode.id);

      ctx.beginPath();
      ctx.strokeStyle = isHighlighted ? '#94a3b8' : '#e2e8f0';
      ctx.lineWidth = isHighlighted ? 1.8 : 1.2;
      ctx.moveTo(sx, sy);
      ctx.lineTo(tx, ty);
      ctx.stroke();

      // Draw edge label only for small graphs or edges touching the selected node (to avoid clutter)
      if (!showAllEdgeLabels && !isHighlighted) return;

      const rawRel = edge.relationship || edge.type || '';
      const edgeLabel = rawRel ? rawRel.replace(/_/g, ' ').toLowerCase() : '';
      if (!edgeLabel) return;

      const midX = (sx + tx) / 2;
      const midY = (sy + ty) / 2;

      ctx.save();
      ctx.font = '9px Inter, sans-serif';
      const textWidth = ctx.measureText(edgeLabel).width;
      ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
      ctx.fillRect(midX - textWidth / 2 - 4, midY - 7, textWidth + 8, 14);
      ctx.fillStyle = '#475569';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(edgeLabel, midX, midY);
      ctx.restore();
    });

    // Draw Nodes
    graphData.nodes.forEach((node) => {
      const nx = node.x || 0;
      const ny = node.y || 0;
      const isSelected = selectedNode?.id === node.id;
      const rawType = getCanonicalNodeKind(node);
      const colors = NODE_COLORS[rawType] || { bg: '#64748b', border: '#475569', text: '#fff' };
      const radius = isSelected ? 24 : 18;

      // Selection Halo
      if (isSelected) {
        ctx.beginPath();
        ctx.arc(nx, ny, radius + 6, 0, 2 * Math.PI);
        ctx.fillStyle = 'rgba(2, 132, 199, 0.15)';
        ctx.fill();
        ctx.strokeStyle = '#0284c7';
        ctx.lineWidth = 2;
        ctx.stroke();
      }

      // Node Circle
      ctx.beginPath();
      ctx.arc(nx, ny, radius, 0, 2 * Math.PI);
      ctx.fillStyle = colors.bg;
      ctx.fill();
      ctx.strokeStyle = colors.border;
      ctx.lineWidth = 2;
      ctx.stroke();

      // Node Type Icon/Letter or short code
      ctx.font = 'bold 10px Inter, sans-serif';
      ctx.fillStyle = colors.text;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const initial = node.label ? node.label.slice(0, 3) : rawType ? rawType[0].toUpperCase() : '?';
      ctx.fillText(initial, nx, ny);

      // Node Label Below with subtle white pill for legibility
      const fullLabel = node.label || node.id;
      const displayLabel =
        isSelected || fullLabel.length <= 24 ? fullLabel : `${fullLabel.slice(0, 22).trimEnd()}…`;
      ctx.font = isSelected ? 'bold 11px Inter, sans-serif' : '10px Inter, sans-serif';
      const labelWidth = ctx.measureText(displayLabel).width;
      const labelY = ny + radius + 5;
      ctx.fillStyle = 'rgba(255, 255, 255, 0.88)';
      ctx.fillRect(nx - labelWidth / 2 - 4, labelY - 1, labelWidth + 8, 14);
      ctx.fillStyle = isSelected ? '#0f172a' : '#334155';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'top';
      ctx.fillText(displayLabel, nx, labelY);
    });

    ctx.restore();
  }, [graphData, selectedNode, zoom, pan]);

  useEffect(() => {
    drawGraph();
  }, [drawGraph]);

  // Handle Canvas Mouse Drag & Click
  const handleMouseDown = (e: React.MouseEvent<HTMLCanvasElement>) => {
    isDraggingRef.current = true;
    dragMovedRef.current = false;
    dragDownPosRef.current = { x: e.clientX, y: e.clientY };
    dragStartRef.current = { x: e.clientX - pan.x, y: e.clientY - pan.y };
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!isDraggingRef.current) return;
    if (Math.hypot(e.clientX - dragDownPosRef.current.x, e.clientY - dragDownPosRef.current.y) > 5) {
      dragMovedRef.current = true;
    }
    setPan({
      x: e.clientX - dragStartRef.current.x,
      y: e.clientY - dragStartRef.current.y,
    });
  };

  const handleMouseUp = (_e: React.MouseEvent<HTMLCanvasElement>) => {
    isDraggingRef.current = false;
  };

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (dragMovedRef.current) return;
    const canvas = canvasRef.current;
    if (!canvas || !graphData) return;

    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;

    const centerX = canvas.clientWidth / 2 + pan.x;
    const centerY = canvas.clientHeight / 2 + pan.y;

    const worldX = (mouseX - centerX) / zoom;
    const worldY = (mouseY - centerY) / zoom;

    // Check hit test
    for (const node of graphData.nodes) {
      const nx = node.x || 0;
      const ny = node.y || 0;
      const dist = Math.hypot(worldX - nx, worldY - ny);
      if (dist <= 25) {
        setSelectedNode(node);
        return;
      }
    }
  };

  const handleWheel = (e: React.WheelEvent<HTMLCanvasElement>) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.1 : 0.9;
    setZoom((z) => Math.min(Math.max(0.3, z * factor), 3.0));
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Knowledge graph"
        back={{ to: '/research', label: 'Research' }}
        description={
          stats
            ? `How courses, prerequisites, programs, departments, faculty and research topics connect: ${(stats.total_nodes ?? stats.node_count ?? 0).toLocaleString()} items and ${(stats.total_edges ?? stats.edge_count ?? 0).toLocaleString()} links. Pick an item to see its neighbourhood.`
            : 'How courses, prerequisites, programs, departments, faculty and research topics connect. Pick an item to see its neighbourhood.'
        }
      />

      {/* Main Workspace Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 items-start">
        {/* Left Column: Explorer Controls */}
        <div className="card p-4 space-y-4">
          <div>
            <label className="eyebrow block mb-1">
              Entity Type
            </label>
            <select
              value={entityType}
              onChange={(e) => setEntityType(e.target.value)}
              className="input-field text-sm py-1.5 cursor-pointer"
            >
              <option value="course">Course (e.g. CS102)</option>
              <option value="faculty">Faculty Member</option>
              <option value="research_area">Research Area</option>
              <option value="unit">Academic Unit</option>
              <option value="program">Degree Program</option>
              <option value="coursehub_resource">CourseHub Resource</option>
            </select>
          </div>

          <div>
            <label className="eyebrow block mb-1">
              Entity Identifier / Code
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={entityId}
                onChange={(e) => setEntityId(e.target.value)}
                placeholder="e.g. CS102 or faculty ID"
                className="input-field text-sm py-1.5"
                onKeyDown={(e) => {
                  if (e.key === 'Enter') loadSubgraph(entityType, entityId, depth);
                }}
              />
              <button
                onClick={() => loadSubgraph(entityType, entityId, depth)}
                className="btn-primary text-sm py-1.5 px-3 flex-shrink-0"
              >
                Go
              </button>
            </div>
          </div>

          <div>
            <label className="eyebrow block mb-1">
              Traversal Depth
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setDepth(1)}
                className={`py-1 text-sm font-semibold rounded-lg border transition-all ${
                  depth === 1
                    ? 'bg-slate-900 text-white border-slate-900'
                    : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                }`}
              >
                1 Hop (Direct)
              </button>
              <button
                type="button"
                onClick={() => setDepth(2)}
                className={`py-1 text-sm font-semibold rounded-lg border transition-all ${
                  depth === 2
                    ? 'bg-slate-900 text-white border-slate-900'
                    : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                }`}
              >
                2 Hops (Network)
              </button>
            </div>
          </div>

          {/* Quick Sample Explore Buttons */}
          <div className="pt-3 border-t border-slate-100">
            <span className="eyebrow block mb-2">
              Sample Entities
            </span>
            <div className="flex flex-wrap gap-1.5">
              {[
                { type: 'course', id: 'CS112', label: 'CS112' },
                { type: 'course', id: 'AI311', label: 'AI311' },
                { type: 'course', id: 'CS231', label: 'CS231' },
                { type: 'unit', id: 'fcse', label: 'FCSE Unit' },
                { type: 'program', id: 'bs-artificial-intelligence', label: 'BS AI' },
              ].map((s) => (
                <button
                  key={s.id}
                  onClick={() => {
                    setEntityType(s.type);
                    setEntityId(s.id);
                  }}
                  className="px-2 py-1 rounded text-xs font-mono bg-slate-50 text-slate-700 border border-slate-200 hover:border-sky-300 hover:bg-sky-50 transition-colors"
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>

          {/* Legend */}
          <div className="pt-3 border-t border-slate-100 space-y-1.5">
            <span className="eyebrow block mb-1">
              Node Type Legend
            </span>
            {Object.entries(NODE_COLORS).map(([type, c]) => (
              <div key={type} className="flex items-center gap-2 text-sm text-slate-600">
                <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ backgroundColor: c.bg }} />
                <span>{NODE_LABELS[type] || type.replace(/_/g, ' ')}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Center: Canvas Workspace */}
        <div className="lg:col-span-3 space-y-3">
          <div className="card relative h-[560px] overflow-hidden bg-white select-none">
            {/* Canvas Toolbar overlay */}
            <div className="absolute top-3 right-3 z-10 flex items-center gap-1.5 bg-white/90 backdrop-blur-xs p-1.5 rounded-lg border border-slate-200 shadow-xs">
              <button
                onClick={() => setZoom((z) => Math.min(3.0, z * 1.2))}
                className="p-1 rounded text-slate-600 hover:bg-slate-100"
                title="Zoom In"
              >
                <ZoomIn className="w-4 h-4" />
              </button>
              <button
                onClick={() => setZoom((z) => Math.max(0.3, z * 0.8))}
                className="p-1 rounded text-slate-600 hover:bg-slate-100"
                title="Zoom Out"
              >
                <ZoomOut className="w-4 h-4" />
              </button>
              <button
                onClick={() => {
                  setPan({ x: 0, y: 0 });
                  setZoom(1.0);
                }}
                className="p-1 rounded text-slate-600 hover:bg-slate-100"
                title="Reset View"
              >
                <Maximize2 className="w-4 h-4" />
              </button>
            </div>

            {loading && (
              <div className="absolute inset-0 z-20 bg-white/60 backdrop-blur-xs flex items-center justify-center">
                <LoadingSpinner message="Traversing graph relationships..." />
              </div>
            )}

            {error && (
              <div className="absolute inset-0 z-20 flex items-center justify-center p-6 bg-white/90">
                <div className="text-center">
                  <p className="text-sm font-semibold text-rose-700">{error}</p>
                  <button
                    onClick={() => loadSubgraph(entityType, entityId, depth)}
                    className="btn-secondary text-sm mt-3 py-1 px-3"
                  >
                    Retry
                  </button>
                </div>
              </div>
            )}

            {!loading && !error && graphData && graphData.nodes.length === 0 && (
              <div className="absolute inset-0 z-10 flex items-center justify-center p-6 pointer-events-none">
                <p className="text-sm text-slate-500 bg-white/90 px-4 py-2 rounded-lg border border-slate-200">
                  No graph entity found for <span className="font-mono">{entityType}:{entityId}</span>.
                </p>
              </div>
            )}

            <canvas
              ref={canvasRef}
              className="w-full h-full cursor-grab active:cursor-grabbing"
              onMouseDown={handleMouseDown}
              onMouseMove={handleMouseMove}
              onMouseUp={handleMouseUp}
              onClick={handleCanvasClick}
              onWheel={handleWheel}
            />
          </div>

          {/* Node Inspector Drawer / Box */}
          {selectedNode && (() => {
            const nodeKind = getCanonicalNodeKind(selectedNode);
            const colonIdx = selectedNode.id.indexOf(':');
            const rawId = colonIdx >= 0 ? selectedNode.id.slice(colonIdx + 1) : selectedNode.id;

            return (
              <div className="card p-4 bg-slate-50 border-slate-200">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <Badge variant="default" size="sm">
                        {NODE_LABELS[nodeKind] || nodeKind}
                      </Badge>
                      <span className="font-mono text-sm font-semibold text-slate-700">
                        ID: {selectedNode.id}
                      </span>
                    </div>
                    <h3 className="text-base font-semibold text-slate-900">
                      {selectedNode.label || selectedNode.id}
                    </h3>

                    {/* Render Node Details if present */}
                    {selectedNode.details && (
                      <div className="mt-2 text-sm text-slate-600 flex flex-wrap gap-x-4 gap-y-1">
                        {Object.entries(selectedNode.details)
                          .filter(([k, v]) => typeof v === 'string' || typeof v === 'number')
                          .slice(0, 4)
                          .map(([k, v]) => (
                            <span key={k}>
                              <strong className="capitalize">{k.replace('_', ' ')}:</strong>{' '}
                              {String(v)}
                            </span>
                          ))}
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-2 flex-shrink-0">
                    <button
                      onClick={() => {
                        setEntityType(nodeKind);
                        setEntityId(rawId);
                      }}
                      className="btn-secondary text-sm py-1 px-2.5"
                    >
                      Center Graph
                    </button>

                    {nodeKind === 'course' && (
                      <Link
                        to={`/courses/${encodeURIComponent(rawId)}`}
                        className="btn-primary text-sm py-1 px-2.5 inline-flex items-center gap-1"
                      >
                        <span>Course Page</span>
                        <ChevronRight className="w-3 h-3" />
                      </Link>
                    )}

                    {nodeKind === 'faculty' && (
                      <Link
                        to={`/faculty/${encodeURIComponent(rawId)}`}
                        className="btn-primary text-sm py-1 px-2.5 inline-flex items-center gap-1"
                      >
                        <span>Faculty Page</span>
                        <ChevronRight className="w-3 h-3" />
                      </Link>
                    )}

                    {nodeKind === 'program' && (
                      <Link
                        to={`/programs/${encodeURIComponent(rawId)}`}
                        className="btn-primary text-sm py-1 px-2.5 inline-flex items-center gap-1"
                      >
                        <span>Program Page</span>
                        <ChevronRight className="w-3 h-3" />
                      </Link>
                    )}
                  </div>
                </div>
              </div>
            );
          })()}
        </div>
      </div>
    </div>
  );
};

export default KnowledgeGraphPage;
