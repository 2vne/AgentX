"use client";

import React, { useEffect, useRef, useState, useCallback } from "react";
import { AgentDisplayState } from "./PixelOfficeCanvas";
import { AgentId } from "./PixelCharacter";

interface PixelDeskOfficeProps {
  agents: AgentDisplayState[];
  selectedAgentId: AgentId | null;
  onSelectAgent: (agentId: AgentId) => void;
  onHoverAgent?: (agentId: AgentId | null) => void;
  soundEnabled?: boolean;
}

// Office Constants matching pixel-agent-desk
const OFFICE_CONSTANTS = {
  TILE_SIZE: 32,
  FRAME_W: 48,
  FRAME_H: 64,
  COLS: 8,
  ANIM_FPS: 8,
  ANIM_INTERVAL: 1000 / 8,
  IDLE_ANIM_INTERVAL: 1000 / 2,
  MOVE_SPEED: 110,
  ARRIVE_THRESHOLD: 3,
};

// Sprite frame indices matching sprite-frames.json
const SPRITE_FRAMES: Record<string, number[]> = {
  down_idle: [0, 1, 2, 3],
  walk_down: [4, 5, 6, 7],
  sit_down: [8, 9, 10, 11],
  sit_work_down: [12, 13, 14, 15],
  left_idle: [16, 17, 18, 19],
  walk_left: [20, 21, 22, 23],
  sit_left: [24, 25, 26, 27],
  sit_work_left: [28, 29, 30, 31],
  right_idle: [32, 33, 34, 35],
  walk_right: [36, 37, 38, 39],
  sit_right: [40, 41, 42, 43],
  sit_work_right: [44, 45, 46, 47],
  up_idle: [48, 49, 50, 51],
  walk_up: [52, 53, 54, 55],
  sit_up: [56, 57, 58, 59],
  sit_work_up: [60, 61, 62, 63],
  dance: [64, 65, 66, 67],
  alert_jump: [68, 69, 70, 71],
};

const IDLE_ANIM_KEYS = new Set([
  "down_idle", "left_idle", "right_idle", "up_idle",
  "sit_down", "sit_left", "sit_right", "sit_up",
  "dance",
]);

// Map agent IDs to avatar files
const AGENT_AVATAR_MAP: Record<AgentId, string> = {
  negotiation: "avatar_0.webp",
  pricing: "avatar_1.webp",
  inventory: "avatar_2.webp",
  security: "avatar_3.webp",
  analytics: "avatar_4.webp",
};

// Seat direction/pose config from pixel-agent-desk
const SEAT_MAP: Record<number, { dir: string; animType: "sit" | "stand" }> = {
  10: { dir: "right", animType: "sit" },
  12: { dir: "right", animType: "sit" },
  18: { dir: "right", animType: "sit" },
  28: { dir: "right", animType: "sit" },
  11: { dir: "left", animType: "sit" },
  13: { dir: "left", animType: "sit" },
  19: { dir: "left", animType: "sit" },
  29: { dir: "left", animType: "sit" },
  24: { dir: "up", animType: "stand" },
  4: { dir: "up", animType: "sit" },
  5: { dir: "up", animType: "sit" },
  6: { dir: "up", animType: "sit" },
  7: { dir: "up", animType: "sit" },
  14: { dir: "up", animType: "sit" },
  15: { dir: "up", animType: "sit" },
};

const IDLE_SEAT_MAP: Record<number, string> = {
  18: "right",
  28: "right",
  24: "dance",
  19: "left",
  29: "left",
};

const LAPTOP_ID_MAP: Record<number, number> = {
  0: 10, 1: 8, 2: 9, 3: 11,
  4: 0, 5: 1, 6: 2, 7: 3,
  8: 12, 9: 14, 10: 15, 11: 13,
  12: 4, 13: 5, 14: 6, 15: 7,
};

interface Spot {
  x: number;
  y: number;
  id?: number;
  type?: "desk" | "meeting" | "idle";
}

interface LaptopSpot {
  x: number;
  y: number;
  dir: "left" | "down" | "up" | "right";
}

interface InternalChar {
  id: AgentId;
  x: number;
  y: number;
  path: { x: number; y: number }[];
  pathIndex: number;
  facingDir: string;
  avatarFile: string;
  currentAnim: string;
  animFrame: number;
  animTimer: number;
  deskIndex?: number;
  agentState: string;
  name: string;
  bubble: string | null;
  color: string;
}

interface VisualEffect {
  id: string;
  type: "confetti" | "warning" | "focus" | "stateChange";
  x: number;
  y: number;
  vx: number;
  vy: number;
  rotation: number;
  vRotation: number;
  startTime: number;
  duration: number;
  alpha: number;
  scale: number;
  color?: string;
}

export function PixelDeskOffice({
  agents,
  selectedAgentId,
  onSelectAgent,
  onHoverAgent,
}: PixelDeskOfficeProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [loading, setLoading] = useState(true);

  // Internal engine states held in refs to avoid React re-renders in 60fps loop
  const engineRef = useRef<{
    bgImg: HTMLImageElement | null;
    fgImg: HTMLImageElement | null;
    skinImages: Record<string, HTMLImageElement>;
    laptopImages: Record<string, HTMLImageElement>;
    laptopOpenImages: Record<string, HTMLImageElement>;
    collisionGrid: boolean[][];
    gridW: number;
    gridH: number;
    deskSpots: Spot[];
    idleSpots: Spot[];
    meetingSpots: Spot[];
    laptopSpots: LaptopSpot[];
    characters: Map<AgentId, InternalChar>;
    seatAssignments: Map<number, AgentId>;
    effects: VisualEffect[];
    lastTime: number;
    rafId: number;
  }>({
    bgImg: null,
    fgImg: null,
    skinImages: {},
    laptopImages: {},
    laptopOpenImages: {},
    collisionGrid: [],
    gridW: 0,
    gridH: 0,
    deskSpots: [],
    idleSpots: [],
    meetingSpots: [],
    laptopSpots: [],
    characters: new Map(),
    seatAssignments: new Map(),
    effects: [],
    lastTime: performance.now(),
    rafId: 0,
  });

  // A* Pathfinding implementation matching office-pathfinder.js
  const findPath = useCallback((startX: number, startY: number, endX: number, endY: number) => {
    const { collisionGrid, gridW, gridH } = engineRef.current;
    const TILE = OFFICE_CONSTANTS.TILE_SIZE;
    if (gridW === 0 || gridH === 0) return [{ x: endX, y: endY }];

    const isWalkable = (gx: number, gy: number) => {
      if (gx < 0 || gy < 0 || gx >= gridW || gy >= gridH) return false;
      return collisionGrid[gy] ? collisionGrid[gy][gx] : false;
    };

    const findNearestWalkable = (gx: number, gy: number) => {
      for (let r = 1; r < 10; r++) {
        for (let dy = -r; dy <= r; dy++) {
          for (let dx = -r; dx <= r; dx++) {
            if (isWalkable(gx + dx, gy + dy)) return { x: gx + dx, y: gy + dy };
          }
        }
      }
      return { x: gx, y: gy };
    };

    let sgx = Math.max(0, Math.min(gridW - 1, Math.floor(startX / TILE)));
    let sgy = Math.max(0, Math.min(gridH - 1, Math.floor(startY / TILE)));
    let egx = Math.max(0, Math.min(gridW - 1, Math.floor(endX / TILE)));
    let egy = Math.max(0, Math.min(gridH - 1, Math.floor(endY / TILE)));

    if (!isWalkable(sgx, sgy)) {
      const ns = findNearestWalkable(sgx, sgy);
      sgx = ns.x; sgy = ns.y;
    }
    if (!isWalkable(egx, egy)) {
      const ne = findNearestWalkable(egx, egy);
      egx = ne.x; egy = ne.y;
    }
    if (sgx === egx && sgy === egy) return [{ x: endX, y: endY }];

    interface PathNode {
      x: number;
      y: number;
      g: number;
      h: number;
      f: number;
      parent: PathNode | null;
    }

    const openSet: PathNode[] = [];
    const closedSet = new Set<string>();
    const h0 = Math.abs(sgx - egx) + Math.abs(sgy - egy);
    openSet.push({ x: sgx, y: sgy, g: 0, h: h0, f: h0, parent: null });

    const dirs = [
      [0, -1], [0, 1], [-1, 0], [1, 0],
      [-1, -1], [1, -1], [-1, 1], [1, 1],
    ];

    while (openSet.length > 0) {
      openSet.sort((a, b) => a.f - b.f);
      const current = openSet.shift()!;
      const key = `${current.x},${current.y}`;

      if (current.x === egx && current.y === egy) {
        const path: { x: number; y: number }[] = [];
        let node: PathNode | null = current;
        while (node) {
          path.unshift({ x: node.x * TILE + 16, y: node.y * TILE + 16 });
          node = node.parent;
        }
        path.shift(); // remove starting node
        if (path.length > 0) {
          path[path.length - 1] = { x: endX, y: endY };
        }
        return path.length > 0 ? path : [{ x: endX, y: endY }];
      }

      closedSet.add(key);

      for (let i = 0; i < dirs.length; i++) {
        const nx = current.x + dirs[i][0];
        const ny = current.y + dirs[i][1];
        const nkey = `${nx},${ny}`;

        if (!isWalkable(nx, ny) || closedSet.has(nkey)) continue;

        // Diagonal clearance check
        if (dirs[i][0] !== 0 && dirs[i][1] !== 0) {
          if (!isWalkable(current.x + dirs[i][0], current.y) ||
              !isWalkable(current.x, current.y + dirs[i][1])) {
            continue;
          }
        }

        const cost = (dirs[i][0] !== 0 && dirs[i][1] !== 0) ? 1.414 : 1;
        const g = current.g + cost;
        const existing = openSet.find((n) => n.x === nx && n.y === ny);

        if (!existing) {
          const h = Math.abs(nx - egx) + Math.abs(ny - egy);
          openSet.push({ x: nx, y: ny, g, h, f: g + h, parent: current });
        } else if (g < existing.g) {
          existing.g = g;
          existing.f = g + existing.h;
          existing.parent = current;
        }
      }
    }

    return [{ x: endX, y: endY }];
  }, []);

  // Spawn visual effects
  const spawnEffect = useCallback((type: VisualEffect["type"], x: number, y: number, color?: string) => {
    const id = Math.random().toString(36).substring(2, 9);
    const now = performance.now();
    const effects = engineRef.current.effects;

    if (type === "confetti") {
      const colors = ["#00ff66", "#00f0ff", "#ff007f", "#ffe600", "#a855f7"];
      for (let i = 0; i < 18; i++) {
        effects.push({
          id: `${id}_${i}`,
          type,
          x: x + (Math.random() - 0.5) * 16,
          y: y - 5,
          vx: (Math.random() - 0.5) * 6,
          vy: -Math.random() * 8 - 2,
          rotation: Math.random() * Math.PI * 2,
          vRotation: (Math.random() - 0.5) * 0.4,
          startTime: now,
          duration: 1400 + Math.random() * 800,
          alpha: 1,
          scale: 0.6 + Math.random() * 0.8,
          color: colors[Math.floor(Math.random() * colors.length)],
        });
      }
    } else if (type === "warning") {
      effects.push({
        id,
        type,
        x,
        y,
        vx: 0,
        vy: -0.2,
        rotation: 0,
        vRotation: 0,
        startTime: now,
        duration: 1200,
        alpha: 1,
        scale: 1,
      });
    } else if (type === "focus") {
      effects.push({
        id,
        type,
        x: x + (Math.random() - 0.5) * 16,
        y: y + (Math.random() - 0.5) * 10,
        vx: (Math.random() - 0.5) * 0.4,
        vy: -0.4 - Math.random() * 0.4,
        rotation: (Math.random() - 0.5) * 0.2,
        vRotation: (Math.random() - 0.5) * 0.05,
        startTime: now,
        duration: 900 + Math.random() * 400,
        alpha: 1,
        scale: 0.8 + Math.random() * 0.4,
        color: color || "#00f0ff",
      });
    } else if (type === "stateChange") {
      effects.push({
        id,
        type,
        x,
        y,
        vx: 0,
        vy: 0,
        rotation: 0,
        vRotation: 0,
        startTime: now,
        duration: 600,
        alpha: 1,
        scale: 0.3,
        color: color || "#00ff66",
      });
    }
  }, []);

  // Assign desk seat
  const assignDesk = useCallback((agentId: AgentId) => {
    const { characters, seatAssignments, deskSpots } = engineRef.current;
    const char = characters.get(agentId);
    if (!char || char.deskIndex !== undefined) return;

    const used = new Set(seatAssignments.keys());
    const available: number[] = [];
    for (let i = 0; i < deskSpots.length; i++) {
      if (!used.has(i)) available.push(i);
    }
    if (available.length === 0) return;

    // Deterministic index based on agent name
    let hash = 0;
    for (let i = 0; i < agentId.length; i++) {
      hash = (hash << 5) - hash + agentId.charCodeAt(i);
      hash |= 0;
    }
    const idx = available[Math.abs(hash) % available.length];
    char.deskIndex = idx;
    seatAssignments.set(idx, agentId);
  }, []);

  // Initialize and load all assets from public/pixel-office
  useEffect(() => {
    let isMounted = true;

    async function loadAssetImage(src: string): Promise<HTMLImageElement> {
      return new Promise((resolve) => {
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = () => {
          console.warn(`[PixelDeskOffice] Failed to load image: ${src}`);
          resolve(img);
        };
        img.src = src;
      });
    }

    async function initEngine() {
      try {
        // 1. Load Background and Foreground
        const bgImg = await loadAssetImage("/pixel-office/office/map/office_bg_32.webp");
        const fgImg = await loadAssetImage("/pixel-office/office/map/office_fg_32.webp");

        if (!isMounted) return;
        engineRef.current.bgImg = bgImg;
        engineRef.current.fgImg = fgImg;

        const bgW = bgImg.naturalWidth || 864;
        const bgH = bgImg.naturalHeight || 800;

        // 2. Parse collision map
        const collisionImg = await loadAssetImage("/pixel-office/office/map/office_collision.webp");
        const collisionCanvas = document.createElement("canvas");
        collisionCanvas.width = collisionImg.naturalWidth;
        collisionCanvas.height = collisionImg.naturalHeight;
        const colCtx = collisionCanvas.getContext("2d");
        if (colCtx) {
          colCtx.drawImage(collisionImg, 0, 0);
          const colData = colCtx.getImageData(0, 0, collisionCanvas.width, collisionCanvas.height).data;
          const TILE = OFFICE_CONSTANTS.TILE_SIZE;
          const gridW = Math.ceil(bgW / TILE);
          const gridH = Math.ceil(bgH / TILE);
          const scaleX = collisionCanvas.width / bgW;
          const scaleY = collisionCanvas.height / bgH;

          const grid: boolean[][] = [];
          for (let gy = 0; gy < gridH; gy++) {
            grid[gy] = [];
            for (let gx = 0; gx < gridW; gx++) {
              const px = Math.floor((gx + 0.5) * TILE * scaleX);
              const py = Math.floor((gy + 0.5) * TILE * scaleY);
              const idx = (py * collisionCanvas.width + px) * 4;
              grid[gy][gx] = colData[idx + 3] < 128; // transparent = walkable
            }
          }
          engineRef.current.collisionGrid = grid;
          engineRef.current.gridW = gridW;
          engineRef.current.gridH = gridH;
        }

        // 3. Parse coordinates (office_xy.webp)
        const xyImg = await loadAssetImage("/pixel-office/office/map/office_xy.webp");
        const xyCanvas = document.createElement("canvas");
        xyCanvas.width = xyImg.naturalWidth;
        xyCanvas.height = xyImg.naturalHeight;
        const xyCtx = xyCanvas.getContext("2d");
        if (xyCtx) {
          xyCtx.drawImage(xyImg, 0, 0);
          const xyData = xyCtx.getImageData(0, 0, xyCanvas.width, xyCanvas.height).data;
          const scaleX = bgW / xyCanvas.width;
          const scaleY = bgH / xyCanvas.height;
          const TILE = OFFICE_CONSTANTS.TILE_SIZE;
          const deskSpots: Spot[] = [];
          const meetingSpots: Spot[] = [];
          const idleSpots: Spot[] = [];
          const seen = new Set<string>();

          for (let y = 0; y < xyCanvas.height; y++) {
            for (let x = 0; x < xyCanvas.width; x++) {
              const idx = (y * xyCanvas.width + x) * 4;
              const r = xyData[idx], g = xyData[idx + 1], b = xyData[idx + 2], a = xyData[idx + 3];
              if (a < 128) continue;

              const gx = Math.floor((x * scaleX) / TILE);
              const gy = Math.floor((y * scaleY) / TILE);
              const key = `${gx},${gy}`;
              if (seen.has(key)) continue;
              seen.add(key);

              const finalX = gx * TILE + 16;
              const finalY = gy * TILE + 32;

              if (b > 200 && r < 80) {
                deskSpots.push({ x: finalX, y: finalY, id: deskSpots.length, type: "desk" });
              } else if (r > 200 && g > 200 && b < 80) {
                meetingSpots.push({ x: finalX, y: finalY, id: meetingSpots.length, type: "meeting" });
              } else if (g > 200 || (r < 50 && g < 50 && b < 50)) {
                idleSpots.push({ x: finalX, y: finalY, id: idleSpots.length, type: "idle" });
              }
            }
          }
          engineRef.current.deskSpots = deskSpots;
          engineRef.current.meetingSpots = meetingSpots;
          engineRef.current.idleSpots = idleSpots;
        }

        // 4. Parse laptop coordinates (office_laptop.webp)
        const laptopObjImg = await loadAssetImage("/pixel-office/office/ojects/office_laptop.webp");
        const lapCanvas = document.createElement("canvas");
        lapCanvas.width = laptopObjImg.naturalWidth;
        lapCanvas.height = laptopObjImg.naturalHeight;
        const lapCtx = lapCanvas.getContext("2d");
        if (lapCtx) {
          lapCtx.drawImage(laptopObjImg, 0, 0);
          const lapData = lapCtx.getImageData(0, 0, lapCanvas.width, lapCanvas.height).data;
          const scaleX = bgW / lapCanvas.width;
          const scaleY = bgH / lapCanvas.height;
          const TILE = OFFICE_CONSTANTS.TILE_SIZE;
          const spots: LaptopSpot[] = [];
          const seen = new Set<string>();

          for (let y = 0; y < lapCanvas.height; y++) {
            for (let x = 0; x < lapCanvas.width; x++) {
              const idx = (y * lapCanvas.width + x) * 4;
              const r = lapData[idx], g = lapData[idx + 1], b = lapData[idx + 2], a = lapData[idx + 3];
              if (a < 128) continue;

              let dir: LaptopSpot["dir"] | null = null;
              if (r > 200 && g > 100 && b < 50) dir = "left";
              else if (r < 50 && g > 200 && b > 200) dir = "down";
              else if (r > 200 && g < 50 && b > 200) dir = "up";
              else if (r < 50 && g < 50 && b > 200) dir = "right";
              if (!dir) continue;

              const gx = Math.floor((x * scaleX) / TILE);
              const gy = Math.floor((y * scaleY) / TILE);
              const key = `${gx},${gy}`;
              if (seen.has(key)) continue;
              seen.add(key);

              spots.push({ x: gx * TILE, y: gy * TILE, dir });
            }
          }
          engineRef.current.laptopSpots = spots;
        }

        // 5. Load Laptop directional sprites (close and open)
        const resDirs = [
          { dir: "down", name: "front" },
          { dir: "up", name: "back" },
          { dir: "left", name: "left" },
          { dir: "right", name: "right" },
        ];
        for (const { dir, name } of resDirs) {
          engineRef.current.laptopImages[dir] = await loadAssetImage(
            `/pixel-office/office/ojects/office_laptop_${name}_close.webp`
          );
          engineRef.current.laptopOpenImages[dir] = await loadAssetImage(
            `/pixel-office/office/ojects/office_laptop_${name}_open.webp`
          );
        }

        // 6. Load Avatar Sprite Sheets
        for (let i = 0; i <= 7; i++) {
          const fn = `avatar_${i}.webp`;
          engineRef.current.skinImages[fn] = await loadAssetImage(`/pixel-office/characters/${fn}`);
        }

        if (isMounted) {
          setLoading(false);
        }
      } catch (err) {
        console.error("[PixelDeskOffice] Initialization error:", err);
      }
    }

    initEngine();

    const engine = engineRef.current;
    return () => {
      isMounted = false;
      if (engine && engine.rafId) {
        cancelAnimationFrame(engine.rafId);
      }
    };
  }, []);

  // Synchronize incoming agents with internal character states
  useEffect(() => {
    if (loading) return;
    const { characters, deskSpots, idleSpots, meetingSpots } = engineRef.current;

    agents.forEach((agent) => {
      let char = characters.get(agent.id);
      const avatarFile = AGENT_AVATAR_MAP[agent.id] || "avatar_0.webp";
      const oldState = char ? char.agentState : null;
      const newState = agent.state.status || "idle";

      if (!char) {
        // Initial placement near middle or at desk
        const spawnSpot = deskSpots[characters.size % (deskSpots.length || 1)] || { x: 432, y: 400 };
        char = {
          id: agent.id,
          x: spawnSpot.x,
          y: spawnSpot.y,
          path: [],
          pathIndex: 0,
          facingDir: "down",
          avatarFile,
          currentAnim: "down_idle",
          animFrame: 0,
          animTimer: 0,
          agentState: newState,
          name: agent.name,
          bubble: agent.state.speech_bubble,
          color: agent.color,
        };
        characters.set(agent.id, char);
        assignDesk(agent.id);
      } else {
        char.name = agent.name;
        char.bubble = agent.state.speech_bubble;
        char.color = agent.color;
        char.agentState = newState;

        if (oldState !== newState) {
          spawnEffect("stateChange", char.x, char.y - 32, agent.color);
          if (newState === "completed") {
            spawnEffect("confetti", char.x, char.y - 45);
          } else if (newState === "escalated" || newState === "error") {
            spawnEffect("warning", char.x, char.y - 65);
          }
        }
      }

      // Target determination based on state
      if (newState === "working" || newState === "thinking") {
        if (char.deskIndex !== undefined && deskSpots[char.deskIndex]) {
          const desk = deskSpots[char.deskIndex];
          if (char.path.length === 0 && Math.abs(char.x - desk.x) > 5) {
            char.path = findPath(char.x, char.y, desk.x, desk.y);
            char.pathIndex = 0;
          }
        }
      } else if (newState === "communicating" || newState === "investigating") {
        // Move into boardroom meeting seats
        if (meetingSpots.length > 0) {
          const seat = meetingSpots[characters.size % meetingSpots.length];
          if (char.path.length === 0 && Math.abs(char.x - seat.x) > 5) {
            char.path = findPath(char.x, char.y, seat.x, seat.y);
            char.pathIndex = 0;
          }
        }
      } else if (newState === "idle" || newState === "waiting_approval") {
        // Move towards lounge / breakroom sofa or idle spots
        if (idleSpots.length > 0) {
          const spot = idleSpots[characters.size % idleSpots.length];
          if (char.path.length === 0 && Math.abs(char.x - spot.x) > 10) {
            char.path = findPath(char.x, char.y, spot.x, spot.y);
            char.pathIndex = 0;
          }
        }
      }
    });
  }, [agents, loading, assignDesk, findPath, spawnEffect]);

  // Main 60 FPS Render and Animation Loop
  useEffect(() => {
    if (loading) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let isRunning = true;

    function renderLoop(now: number) {
      if (!isRunning || !ctx || !canvas) return;
      const deltaMs = Math.min(now - engineRef.current.lastTime, 100);
      engineRef.current.lastTime = now;
      const deltaSec = deltaMs / 1000;

      // 1. Update character movement & animations
      const {
        characters,
        deskSpots,
        idleSpots,
        meetingSpots,
        laptopSpots,
        laptopImages,
        laptopOpenImages,
        skinImages,
        bgImg,
        fgImg,
        effects,
      } = engineRef.current;

      characters.forEach((char) => {
        const isArrived = char.path.length === 0 || char.pathIndex >= char.path.length;

        if (isArrived) {
          // Find if standing at desk, meeting, or idle
          const allSpots = [...deskSpots, ...meetingSpots, ...idleSpots];
          const currentSpot = allSpots.find(
            (s) => Math.abs(s.x - char.x) < 8 && Math.abs(s.y - char.y) < 8
          );

          if (char.agentState === "completed") {
            char.currentAnim = "dance";
          } else if (char.agentState === "escalated" || char.agentState === "error") {
            char.currentAnim = "alert_jump";
          } else if (currentSpot && currentSpot.type === "idle") {
            const entry = currentSpot.id !== undefined ? IDLE_SEAT_MAP[currentSpot.id] : "down";
            char.currentAnim = entry === "dance" ? "dance" : `sit_${entry || "down"}`;
          } else if (currentSpot && (currentSpot.type === "desk" || currentSpot.type === "meeting")) {
            const seatCfg = currentSpot.id !== undefined ? SEAT_MAP[currentSpot.id] : null;
            const dir = seatCfg ? seatCfg.dir : "down";
            char.facingDir = dir;
            const isWorking = char.agentState === "working" || char.agentState === "thinking";
            char.currentAnim = isWorking ? `sit_work_${dir}` : `sit_${dir}`;
          } else {
            char.currentAnim = `${char.facingDir || "down"}_idle`;
          }
        } else {
          // Walk towards next waypoint
          const target = char.path[char.pathIndex];
          const dx = target.x - char.x;
          const dy = target.y - char.y;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < OFFICE_CONSTANTS.ARRIVE_THRESHOLD) {
            char.x = target.x;
            char.y = target.y;
            char.pathIndex++;
          } else {
            const speed = OFFICE_CONSTANTS.MOVE_SPEED * deltaSec;
            char.x += (dx / dist) * speed;
            char.y += (dy / dist) * speed;
            const dir = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : (dy > 0 ? "down" : "up");
            char.facingDir = dir;
            char.currentAnim = `walk_${dir}`;
          }
        }

        // Animation frame ticking
        char.animTimer += deltaMs;
        const interval = IDLE_ANIM_KEYS.has(char.currentAnim)
          ? OFFICE_CONSTANTS.IDLE_ANIM_INTERVAL
          : OFFICE_CONSTANTS.ANIM_INTERVAL;

        if (char.animTimer >= interval) {
          char.animTimer -= interval;
          const frames = SPRITE_FRAMES[char.currentAnim] || SPRITE_FRAMES.down_idle;
          char.animFrame = (char.animFrame + 1) % frames.length;
        }

        // Particle sparks when working
        if (char.agentState === "working" && Math.random() < 0.04) {
          spawnEffect("focus", char.x, char.y - 40, char.color);
        }
      });

      // 2. Update visual effects
      engineRef.current.effects = effects.filter((fx) => {
        const elapsed = now - fx.startTime;
        if (elapsed > fx.duration) return false;
        fx.alpha = 1 - elapsed / fx.duration;
        fx.x += fx.vx * (deltaMs / 16);
        fx.y += fx.vy * (deltaMs / 16);
        fx.rotation += fx.vRotation * (deltaMs / 16);
        if (fx.type === "confetti") {
          fx.vy += 0.15;
          fx.vx *= 0.98;
        } else if (fx.type === "focus") {
          fx.vy -= 0.02;
        }
        return true;
      });

      // 3. Clear Canvas & Set Crisp Rendering
      ctx.imageSmoothingEnabled = false;
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // 4. Draw Background Floorplan
      if (bgImg && bgImg.complete && bgImg.naturalWidth > 0) {
        ctx.drawImage(bgImg, 0, 0, canvas.width, canvas.height);
      }

      // 5. Draw Laptops on Desks (open if agent is working there)
      const charArr = Array.from(characters.values());
      for (let i = 0; i < laptopSpots.length; i++) {
        const spot = laptopSpots[i];
        const seatId = LAPTOP_ID_MAP[i] !== undefined ? LAPTOP_ID_MAP[i] : i;
        const isAtDesk = charArr.some(
          (c) =>
            c.deskIndex === seatId &&
            (c.agentState === "working" || c.agentState === "thinking")
        );
        const img = isAtDesk ? laptopOpenImages[spot.dir] : laptopImages[spot.dir];
        if (img && img.complete && img.naturalWidth > 0) {
          ctx.drawImage(img, spot.x, spot.y);
        }
      }

      // 6. Draw Characters Sorted by Y (depth sorting)
      const sortedChars = [...charArr].sort((a, b) => a.y - b.y);

      sortedChars.forEach((char) => {
        const img = skinImages[char.avatarFile] || skinImages["avatar_0.webp"];
        if (img && img.complete && img.naturalWidth > 0) {
          const frames = SPRITE_FRAMES[char.currentAnim] || SPRITE_FRAMES.down_idle;
          const frameIdx = frames[char.animFrame % frames.length];
          const sx = (frameIdx % OFFICE_CONSTANTS.COLS) * OFFICE_CONSTANTS.FRAME_W;
          const sy = Math.floor(frameIdx / OFFICE_CONSTANTS.COLS) * OFFICE_CONSTANTS.FRAME_H;

          // Selection Glow
          if (selectedAgentId === char.id) {
            ctx.save();
            ctx.fillStyle = "rgba(0, 240, 255, 0.35)";
            ctx.strokeStyle = "#00f0ff";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.ellipse(char.x, char.y - 2, 20, 10, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();
            ctx.restore();
          }

          // Sprite
          ctx.drawImage(
            img,
            sx,
            sy,
            OFFICE_CONSTANTS.FRAME_W,
            OFFICE_CONSTANTS.FRAME_H,
            Math.round(char.x - OFFICE_CONSTANTS.FRAME_W / 2),
            Math.round(char.y - OFFICE_CONSTANTS.FRAME_H + 4),
            OFFICE_CONSTANTS.FRAME_W,
            OFFICE_CONSTANTS.FRAME_H
          );

          // Name Tag & Status (High-visibility pixel style matching pixel-agent-desk)
          ctx.save();
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";

          const nameStr = char.name.toUpperCase().replace(" AGENT", "");
          const statusStr = char.agentState.toUpperCase();
          const isSelected = selectedAgentId === char.id;

          // Status colors
          const statusColors: Record<string, { bg: string; text: string }> = {
            WORKING: { bg: "#00ff66", text: "#05080c" },
            THINKING: { bg: "#8b5cf6", text: "#ffffff" },
            INVESTIGATING: { bg: "#00f0ff", text: "#05080c" },
            COMMUNICATING: { bg: "#00f0ff", text: "#05080c" },
            WAITING_APPROVAL: { bg: "#ffe600", text: "#05080c" },
            ESCALATED: { bg: "#ff007f", text: "#ffffff" },
            COMPLETED: { bg: "#00ff66", text: "#05080c" },
            ERROR: { bg: "#ff0055", text: "#ffffff" },
            IDLE: { bg: "#334155", text: "#e2e8f0" },
          };
          const badge = statusColors[statusStr] || statusColors.IDLE;

          // Role Tag Box
          ctx.font = "bold 8px 'Press Start 2P', monospace";
          const nameTw = ctx.measureText(nameStr).width;
          const tagW = Math.max(nameTw + 16, 68);
          const tagH = 14;
          const tagX = Math.round(char.x - tagW / 2);
          const tagY = Math.round(char.y - OFFICE_CONSTANTS.FRAME_H - 12);

          // Dark Role Box
          ctx.fillStyle = "rgba(7, 12, 20, 0.96)";
          ctx.fillRect(tagX, tagY, tagW, tagH);
          ctx.strokeStyle = isSelected ? "#00f0ff" : char.color;
          ctx.lineWidth = 2;
          ctx.strokeRect(tagX, tagY, tagW, tagH);

          // Role Text
          ctx.fillStyle = isSelected ? "#00f0ff" : "#ffffff";
          ctx.fillText(nameStr, Math.round(char.x), tagY + tagH / 2);

          // Status Badge above name
          ctx.font = "bold 6.5px 'Press Start 2P', monospace";
          const statusTw = ctx.measureText(statusStr).width;
          const sBoxW = statusTw + 10;
          const sBoxH = 11;
          const sBoxX = Math.round(char.x - sBoxW / 2);
          const sBoxY = tagY - sBoxH - 3;

          ctx.fillStyle = badge.bg;
          ctx.fillRect(sBoxX, sBoxY, sBoxW, sBoxH);
          ctx.strokeStyle = "#000000";
          ctx.lineWidth = 1;
          ctx.strokeRect(sBoxX, sBoxY, sBoxW, sBoxH);

          ctx.fillStyle = badge.text;
          ctx.fillText(statusStr, Math.round(char.x), sBoxY + sBoxH / 2);

          // Speech Bubble (Opaque white with dark crisp text matching repo)
          if (char.bubble) {
            const bText = char.bubble.length > 32 ? char.bubble.slice(0, 30) + "..." : char.bubble;
            ctx.font = "bold 8px 'Press Start 2P', monospace";
            const bTw = ctx.measureText(bText).width;
            const bW = Math.max(bTw + 20, 80);
            const bH = 20;
            const bX = Math.round(char.x - bW / 2);
            const bY = sBoxY - bH - 6;

            // Pure white bubble
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(bX, bY, bW, bH);
            ctx.strokeStyle = "#000000";
            ctx.lineWidth = 2;
            ctx.strokeRect(bX, bY, bW, bH);

            // Downward pointer tail
            ctx.fillStyle = "#ffffff";
            ctx.beginPath();
            ctx.moveTo(char.x - 5, bY + bH);
            ctx.lineTo(char.x + 5, bY + bH);
            ctx.lineTo(char.x, bY + bH + 6);
            ctx.closePath();
            ctx.fill();
            ctx.stroke();

            // Cover tail inner seam
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(char.x - 4, bY + bH - 2, 8, 3);

            // Text in bold black/charcoal
            ctx.fillStyle = "#090d16";
            ctx.fillText(bText, Math.round(char.x), bY + bH / 2);
          }
          ctx.restore();
        }
      });

      // 7. Draw Foreground Overlay (Trees, partitions, pillars)
      if (fgImg && fgImg.complete && fgImg.naturalWidth > 0) {
        ctx.drawImage(fgImg, 0, 0, canvas.width, canvas.height);
      }

      // 8. Render Visual Effects (Confetti, Focus sparks, Warnings)
      engineRef.current.effects.forEach((fx) => {
        ctx.save();
        ctx.translate(fx.x, fx.y);
        ctx.rotate(fx.rotation);
        ctx.scale(fx.scale, fx.scale);
        ctx.globalAlpha = fx.alpha;

        if (fx.type === "confetti") {
          ctx.fillStyle = fx.color || "#00ff66";
          ctx.fillRect(-2, -3, 4, 6);
        } else if (fx.type === "focus") {
          ctx.fillStyle = fx.color || "#00f0ff";
          ctx.beginPath();
          ctx.arc(0, 0, 2.5, 0, Math.PI * 2);
          ctx.fill();
        } else if (fx.type === "warning") {
          ctx.fillStyle = "#ffe600";
          ctx.strokeStyle = "#000";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.moveTo(0, -10);
          ctx.lineTo(9, 6);
          ctx.lineTo(-9, 6);
          ctx.closePath();
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = "#000";
          ctx.font = "bold 9px Arial";
          ctx.textAlign = "center";
          ctx.fillText("!", 0, 4);
        } else if (fx.type === "stateChange") {
          const elapsed = performance.now() - fx.startTime;
          const t = elapsed / fx.duration;
          const radius = 6 + t * 22;
          ctx.strokeStyle = fx.color || "#00ff66";
          ctx.lineWidth = 2 * (1 - t);
          ctx.beginPath();
          ctx.arc(0, 0, radius, 0, Math.PI * 2);
          ctx.stroke();
        }

        ctx.restore();
      });

      engineRef.current.rafId = requestAnimationFrame(renderLoop);
    }

    engineRef.current.rafId = requestAnimationFrame(renderLoop);

    const engine = engineRef.current;
    return () => {
      isRunning = false;
      if (engine && engine.rafId) {
        cancelAnimationFrame(engine.rafId);
      }
    };
  }, [loading, selectedAgentId, spawnEffect]);

  // Handle canvas click to select agents
  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    const clickX = (e.clientX - rect.left) * scaleX;
    const clickY = (e.clientY - rect.top) * scaleY;

    let clickedAgent: AgentId | null = null;
    let minDist = 38;

    engineRef.current.characters.forEach((char) => {
      const dx = char.x - clickX;
      const dy = char.y - 20 - clickY;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < minDist) {
        minDist = dist;
        clickedAgent = char.id;
      }
    });

    if (clickedAgent) {
      onSelectAgent(clickedAgent);
    }
  };

  const handleCanvasMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!onHoverAgent) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    const mx = (e.clientX - rect.left) * scaleX;
    const my = (e.clientY - rect.top) * scaleY;

    let hovered: AgentId | null = null;
    let minDist = 36;
    engineRef.current.characters.forEach((char) => {
      const dx = char.x - mx;
      const dy = char.y - 20 - my;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < minDist) {
        minDist = dist;
        hovered = char.id;
      }
    });
    onHoverAgent(hovered);
  };

  return (
    <div className="relative w-full aspect-[864/800] overflow-hidden border-2 border-zinc-800 bg-[#141b24] shadow-inner select-none">
      {loading && (
        <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-[#070b12]/90 text-[#00ff66] pixel-font text-xs">
          <div className="w-5 h-5 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin mb-2" />
          <span>LOADING PIXEL-AGENT-DESK OFFICE ASSETS...</span>
        </div>
      )}
      <canvas
        ref={canvasRef}
        width={864}
        height={800}
        onClick={handleCanvasClick}
        onMouseMove={handleCanvasMouseMove}
        className="h-full w-full pixel-art cursor-pointer"
        style={{ imageRendering: "pixelated" }}
      />
    </div>
  );
}
