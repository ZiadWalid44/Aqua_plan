import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  AlertTriangle,
  Box,
  Factory,
  MapPin,
  Maximize2,
  Minimize2,
  Navigation,
  Pause,
  Play,
  Radar,
  RotateCcw,
  ShieldAlert,
  Sprout,
  Trash2,
  Waves,
  Wrench,
} from 'lucide-react';

interface PipeLineSpec {
  id: string;
  code: string;
  zoneAr: string;
  zoneEn: string;
  diameterMm: number;
  material: string;
  lengthM: number;
  hasLeak: boolean;
  leakPosM: number;
  leakLossM3Hr: number;
  pressureDropBar: number;
  acousticDb: number;
  nearestAccessCode: string;
  nearestAccessDistM: number;
  nearestAccessDirAr: string;
  nearestAccessDirEn: string;
  landmarkAr: string;
  landmarkEn: string;
}

const PIPE_LINES: PipeLineSpec[] = [
  {
    id: 'line-a',
    code: 'LINE-A-600',
    zoneAr: 'خط تغذية قرية النور (نطاق أ)',
    zoneEn: 'Al-Noor Village Feeder (Zone A)',
    diameterMm: 600,
    material: 'Ductile Iron',
    lengthM: 1000,
    hasLeak: true,
    leakPosM: 420,
    leakLossM3Hr: 18.4,
    pressureDropBar: -1.4,
    acousticDb: 78,
    nearestAccessCode: 'MH-14 (غرفة محبس 14)',
    nearestAccessDistM: 35,
    nearestAccessDirAr: '35 متر للأمام',
    nearestAccessDirEn: '35m ahead',
    landmarkAr: 'بجوار كوبري الترعة — مدخل الطريق الزراعي',
    landmarkEn: 'Near Canal Bridge — Agricultural Road Entry',
  },
  {
    id: 'line-b',
    code: 'LINE-B-400',
    zoneAr: 'خط تغذية قرية الأمل (نطاق ب)',
    zoneEn: 'Al-Amal Village Feeder (Zone B)',
    diameterMm: 400,
    material: 'uPVC High-Pressure',
    lengthM: 1000,
    hasLeak: true,
    leakPosM: 680,
    leakLossM3Hr: 11.2,
    pressureDropBar: -0.9,
    acousticDb: 69,
    nearestAccessCode: 'MH-22 (مطبق تفتيش 22)',
    nearestAccessDistM: 22,
    nearestAccessDirAr: '22 متر للخلف',
    nearestAccessDirEn: '22m behind',
    landmarkAr: 'تقاطع طريق الوحدة الصحية — قرية الأمل',
    landmarkEn: 'Health Unit Intersection — Al-Amal Village',
  },
  {
    id: 'line-c',
    code: 'LINE-C-500',
    zoneAr: 'خط تغذية قرية السلام (نطاق ج)',
    zoneEn: 'Al-Salam Village Feeder (Zone C)',
    diameterMm: 500,
    material: 'HDPE PN16',
    lengthM: 1000,
    hasLeak: false,
    leakPosM: 0,
    leakLossM3Hr: 0,
    pressureDropBar: -0.1,
    acousticDb: 28,
    nearestAccessCode: 'MH-08 (غرفة محبس 08)',
    nearestAccessDistM: 18,
    nearestAccessDirAr: 'خط سليم ومستقر',
    nearestAccessDirEn: 'Line healthy & stable',
    landmarkAr: 'محطة رفع السلام الفرعية',
    landmarkEn: 'Al-Salam Booster Station',
  },
];

interface PollutionHotspot {
  id: string;
  type: 'factory' | 'farm' | 'dumping';
  kmUpstream: number;
  svgX: number;
  svgY: number;
  nameAr: string;
  nameEn: string;
  repeatCountAr: string;
  repeatCountEn: string;
  patternAr: string;
  patternEn: string;
  severity: 'critical' | 'high';
  simTurbidity: number;
  simPh: number;
  fingerprint: { labelAr: string; labelEn: string; value: string; normal: string; pct: number }[];
  actionAr: string;
  actionEn: string;
}

const POLLUTION_HOTSPOTS: PollutionHotspot[] = [
  {
    id: 'hs-factory-1',
    type: 'factory',
    kmUpstream: 4.2,
    svgX: 540,
    svgY: 112,
    nameAr: 'صرف مصنع صباغة ومنسوجات غير مرخص',
    nameEn: 'Unlicensed Dyeing & Textile Factory Discharge',
    repeatCountAr: '7 مرات خلال 30 يوم',
    repeatCountEn: '7 incidents / 30 days',
    patternAr: 'ذروة الصرف بين 11:00 مساءً و 02:00 فجراً',
    patternEn: 'Peak discharge between 23:00 and 02:00',
    severity: 'critical',
    simTurbidity: 78,
    simPh: 8.6,
    fingerprint: [
      { labelAr: 'الأكسجين الكيميائي (COD)', labelEn: 'Chemical Oxygen Demand (COD)', value: '410 mg/L', normal: '< 40 mg/L', pct: 94 },
      { labelAr: 'صدمة قلوية (pH Shock)', labelEn: 'Alkaline pH Shock', value: '9.4 pH', normal: '7.2 - 7.8', pct: 88 },
      { labelAr: 'لون ومعادن ثقيلة (Cr)', labelEn: 'Color & Heavy Metals (Cr)', value: 'High', normal: 'ND', pct: 85 },
    ],
    actionAr: 'إخطار فوري لجهاز شؤون البيئة (EEAA) + تفعيل الكربون المنشط وضبط الـ pH قبل المأخذ.',
    actionEn: 'Alert Environmental Affairs Agency (EEAA) + activate PAC dosing & pH neutralization.',
  },
  {
    id: 'hs-farm-1',
    type: 'farm',
    kmUpstream: 7.8,
    svgX: 310,
    svgY: 185,
    nameAr: 'مصرف زراعي — تجمّع مزارع وأسمدة نيتروجينية',
    nameEn: 'Agricultural Drain — Fertilizer & Farm Runoff',
    repeatCountAr: '12 مرة خلال 30 يوم',
    repeatCountEn: '12 incidents / 30 days',
    patternAr: 'متكرر أيام الغسيل الزراعي (الأحد والأربعاء)',
    patternEn: 'Recurring on irrigation wash days (Sun & Wed)',
    severity: 'high',
    simTurbidity: 52,
    simPh: 7.6,
    fingerprint: [
      { labelAr: 'الأمونيا (NH3-N)', labelEn: 'Ammonia (NH3-N)', value: '2.9 mg/L', normal: '< 0.5 mg/L', pct: 90 },
      { labelAr: 'النترات (NO3)', labelEn: 'Nitrates (NO3)', value: '48 mg/L', normal: '< 10 mg/L', pct: 82 },
      { labelAr: 'الفوسفات والطحالب', labelEn: 'Phosphates & Algae Load', value: '3.4 mg/L', normal: '< 0.4 mg/L', pct: 76 },
    ],
    actionAr: 'رفع جرعة الكلور المبدئي (Breakpoint Chlorination) + إخطار هندسة الري لتطهير المصرف.',
    actionEn: 'Increase pre-chlorination (Breakpoint Chlorination) + notify Irrigation Authority.',
  },
  {
    id: 'hs-dump-1',
    type: 'dumping',
    kmUpstream: 2.1,
    svgX: 690,
    svgY: 162,
    nameAr: 'نقطة إلقاء نفايات صلبة وعربات كسح متكررة',
    nameEn: 'Recurring Illegal Dumping & Septage Hotspot',
    repeatCountAr: '5 مرات خلال 14 يوم',
    repeatCountEn: '5 incidents / 14 days',
    patternAr: 'رصد مفاجئ للعكارة وانخفاض الأكسجين ليلاً',
    patternEn: 'Sudden nocturnal turbidity surge & DO drop',
    severity: 'critical',
    simTurbidity: 95,
    simPh: 7.0,
    fingerprint: [
      { labelAr: 'قفزة عكارة مفاجئة', labelEn: 'Sudden Turbidity Surge', value: '+68 NTU', normal: '15 - 25 NTU', pct: 96 },
      { labelAr: 'انهيار الأكسجين الذائب (DO)', labelEn: 'Dissolved Oxygen Drop', value: '3.1 mg/L', normal: '> 6.0 mg/L', pct: 84 },
      { labelAr: 'مؤشر بكتيري (Coliform Risk)', labelEn: 'Microbial Load Risk', value: 'Critical', normal: 'Low', pct: 91 },
    ],
    actionAr: 'توجيه دورية بيئية للكيلو 2.1 + تشغيل المحاكي فوراً لرفع جرعة الشبّة والبوليمر والكلور.',
    actionEn: 'Dispatch environmental patrol to KM 2.1 + run simulator for Alum/Polymer/Chlorine surge.',
  },
  {
    id: 'hs-factory-2',
    type: 'factory',
    kmUpstream: 9.5,
    svgX: 165,
    svgY: 122,
    nameAr: 'مصنع ألبان ومواد غذائية (صرف عضوي)',
    nameEn: 'Dairy & Food Processing Plant (Organic Effluent)',
    repeatCountAr: '4 مرات خلال 30 يوم',
    repeatCountEn: '4 incidents / 30 days',
    patternAr: 'ارتفاع دوري بعد وردية غسيل خطوط الإنتاج',
    patternEn: 'Periodic spikes after production line washdown',
    severity: 'high',
    simTurbidity: 44,
    simPh: 6.5,
    fingerprint: [
      { labelAr: 'الأكسجين الحيوي (BOD5)', labelEn: 'Biochemical Oxygen Demand', value: '280 mg/L', normal: '< 30 mg/L', pct: 86 },
      { labelAr: 'زيوت وشحوم سطحية', labelEn: 'Surface Oil & Grease', value: '19 mg/L', normal: '< 2 mg/L', pct: 74 },
      { labelAr: 'انخفاض pH حمضي', labelEn: 'Acidic pH Shift', value: '6.3 pH', normal: '7.2 - 7.8', pct: 68 },
    ],
    actionAr: 'إخطار الجهات الرقابية لتركيب وحدة معالجة أولية + تشغيل كاشط الزيوت بالمأخذ.',
    actionEn: 'Issue compliance notice for pre-treatment unit + activate intake oil skimmer.',
  },
];

export const DigitalTwinView: React.FC = () => {
  const { i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const navigate = useNavigate();

  const [activeSubTab, setActiveSubTab] = useState<'pipe3d' | 'radar'>('pipe3d');
  const [selectedPipeId, setSelectedPipeId] = useState<string>('line-a');
  const [cameraM, setCameraM] = useState<number>(80);
  const [isFlying, setIsFlying] = useState<boolean>(false);
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);
  const [selectedHotspotId, setSelectedHotspotId] = useState<string>('hs-factory-1');

  const viewportContainerRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const cameraRef = useRef<number>(cameraM);
  const isFlyingRef = useRef<boolean>(isFlying);
  cameraRef.current = cameraM;
  isFlyingRef.current = isFlying;

  const selectedPipe = PIPE_LINES.find((p) => p.id === selectedPipeId) ?? PIPE_LINES[0];
  const selectedHotspot = POLLUTION_HOTSPOTS.find((h) => h.id === selectedHotspotId) ?? POLLUTION_HOTSPOTS[0];

  const distToLeak = selectedPipe.hasLeak ? selectedPipe.leakPosM - cameraM : null;
  const isAtLeak = selectedPipe.hasLeak && Math.abs(selectedPipe.leakPosM - cameraM) <= 18;

  const handleSelectPipe = (pipe: PipeLineSpec) => {
    setSelectedPipeId(pipe.id);
    setIsFlying(false);
    setCameraM(pipe.hasLeak ? Math.max(20, pipe.leakPosM - 220) : 100);
  };

  // Fullscreen toggle & listener
  const toggleFullscreen = async () => {
    const el = viewportContainerRef.current;
    if (!el) return;
    try {
      if (!document.fullscreenElement) {
        await el.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch {
      // Fallback if browser blocks fullscreen
    }
  };

  useEffect(() => {
    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  // Auto Fly-Through loop
  useEffect(() => {
    if (!isFlying) return;
    const targetStop = selectedPipe.hasLeak ? Math.max(0, selectedPipe.leakPosM - 14) : selectedPipe.lengthM - 20;

    const timer = window.setInterval(() => {
      setCameraM((prev) => {
        if (prev >= targetStop) {
          setIsFlying(false);
          return targetStop;
        }
        return Math.min(targetStop, prev + 3.5);
      });
    }, 40);

    return () => window.clearInterval(timer);
  }, [isFlying, selectedPipe]);

  // Upgraded 3D Pipe Interior Canvas Renderer
  useEffect(() => {
    if (activeSubTab !== 'pipe3d') return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId = 0;
    let tick = 0;

    const render = () => {
      tick += 0.055;

      // Sync canvas internal resolution to display size for crisp Fullscreen
      const rect = canvas.getBoundingClientRect();
      const targetW = Math.max(640, Math.floor(rect.width));
      const targetH = Math.max(360, Math.floor(rect.height));
      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }

      const w = canvas.width;
      const h = canvas.height;
      const bobX = isFlyingRef.current ? Math.sin(tick * 1.8) * 4 : Math.sin(tick * 0.5) * 1.2;
      const bobY = isFlyingRef.current ? Math.cos(tick * 3.6) * 3.5 : Math.cos(tick * 0.6) * 1.0;
      const cx = w / 2 + bobX;
      const cy = h / 2 + bobY;
      const focal = Math.min(w, h) * 0.68;
      const pipeRadius = 118;
      const camPos = cameraRef.current;

      // 1. Deep tunnel background + Robot Headlight Cone
      ctx.fillStyle = '#030811';
      ctx.fillRect(0, 0, w, h);

      const bgGrad = ctx.createRadialGradient(cx, cy, 6, cx, cy, Math.max(w, h) * 0.62);
      bgGrad.addColorStop(0, '#0f365c');
      bgGrad.addColorStop(0.28, '#09223b');
      bgGrad.addColorStop(0.62, '#051221');
      bgGrad.addColorStop(1, '#02060c');
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, w, h);

      // 2. Longitudinal Pipe Ribs & Metallic Highlights
      const maxDepth = 200;
      const minDepth = 6;
      for (let i = 0; i < 16; i++) {
        const angle = (i / 16) * Math.PI * 2;
        const x1 = cx + (Math.cos(angle) * pipeRadius * focal) / minDepth;
        const y1 = cy + (Math.sin(angle) * pipeRadius * focal) / minDepth;
        const x2 = cx + (Math.cos(angle) * pipeRadius * focal) / maxDepth;
        const y2 = cy + (Math.sin(angle) * pipeRadius * focal) / maxDepth;

        const isTopHighlight = angle > Math.PI * 1.2 && angle < Math.PI * 1.8;
        ctx.strokeStyle = isTopHighlight ? 'rgba(125, 211, 252, 0.22)' : 'rgba(56, 189, 248, 0.12)';
        ctx.lineWidth = isTopHighlight ? 1.5 : 1;
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
      }

      // 3. Pipe Rings, Wet Wall Bands & Flowing Water Floor (back-to-front)
      const firstRingM = Math.floor(camPos / 8) * 8 + 8;
      for (let m = firstRingM + 184; m >= firstRingM; m -= 8) {
        const dz = m - camPos;
        if (dz <= 4 || dz > maxDepth) continue;
        const r = (pipeRadius * focal) / dz;
        const alpha = Math.max(0.05, Math.min(0.92, 1 - dz / maxDepth));

        // Pipe joint ring
        const isMajor = m % 40 === 0;
        ctx.strokeStyle = isMajor
          ? `rgba(14, 165, 233, ${alpha * 0.95})`
          : `rgba(56, 189, 248, ${alpha * 0.34})`;
        ctx.lineWidth = isMajor ? 2.6 : 1.1;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.stroke();

        // Flowing water surface chord + translucent water fill at bottom
        const wave = Math.sin(tick * 2.6 + m * 0.3) * (r * 0.02);
        const waterY = cy + r * 0.44 + wave;
        const halfChord = Math.sqrt(Math.max(0, r * r - (waterY - cy) * (waterY - cy)));

        ctx.strokeStyle = `rgba(34, 211, 238, ${alpha * 0.55})`;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(cx - halfChord, waterY);
        ctx.lineTo(cx + halfChord, waterY);
        ctx.stroke();

        // Subtle water shimmer streaks
        if (dz < 110) {
          ctx.strokeStyle = `rgba(186, 230, 253, ${alpha * 0.25})`;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(cx - halfChord * 0.45, waterY + 3);
          ctx.lineTo(cx + halfChord * 0.25, waterY + 3);
          ctx.stroke();
        }

        // Distance marker every 40m
        if (isMajor && dz < 120 && dz > 12) {
          ctx.fillStyle = `rgba(186, 230, 253, ${alpha})`;
          ctx.font = 'bold 12px monospace';
          ctx.fillText(`${m}m`, cx - r * 0.76, cy - r * 0.32);
        }
      }

      // 4. Floating Micro-Particles (water mist / motion sense)
      for (let i = 0; i < 24; i++) {
        const pz = ((i * 19 - camPos * 1.4 - tick * 8) % 140 + 140) % 140 + 10;
        const angle = i * 2.39996;
        const dist = (0.25 + (i % 5) * 0.14) * pipeRadius;
        const px = cx + (Math.cos(angle) * dist * focal) / pz;
        const py = cy + (Math.sin(angle) * dist * focal) / pz;
        const pa = Math.max(0.08, 1 - pz / 150) * 0.5;
        ctx.fillStyle = `rgba(186, 230, 253, ${pa})`;
        ctx.beginPath();
        ctx.arc(px, py, Math.max(0.8, 22 / pz), 0, Math.PI * 2);
        ctx.fill();
      }

      // 5. Upgraded 3D Leak Fracture, Pressurized Water Jet & Splash Ripples
      if (selectedPipe.hasLeak) {
        const leakDz = selectedPipe.leakPosM - camPos;
        if (leakDz > 4 && leakDz < maxDepth) {
          const r = (pipeRadius * focal) / leakDz;
          const leakAngle = -0.35; // Upper-right pipe wall
          const lx = cx + Math.cos(leakAngle) * r * 0.94;
          const ly = cy + Math.sin(leakAngle) * r * 0.94;
          const scale = Math.max(0.32, Math.min(2.6, 48 / leakDz));
          const splashX = cx + r * 0.12;
          const splashY = cy + r * 0.45;

          // Pulsing red/amber acoustic sonar rings
          for (let p = 0; p < 3; p++) {
            const pulse = (tick * 1.3 + p * 0.33) % 1;
            ctx.strokeStyle = `rgba(244, 63, 94, ${(1 - pulse) * 0.9})`;
            ctx.lineWidth = 2.2;
            ctx.beginPath();
            ctx.arc(lx, ly, (12 + pulse * 62) * scale, 0, Math.PI * 2);
            ctx.stroke();
          }

          // Glowing fracture core
          const leakGrad = ctx.createRadialGradient(lx, ly, 2, lx, ly, 30 * scale);
          leakGrad.addColorStop(0, 'rgba(255, 255, 255, 1)');
          leakGrad.addColorStop(0.3, 'rgba(251, 113, 133, 0.95)');
          leakGrad.addColorStop(0.7, 'rgba(225, 29, 72, 0.45)');
          leakGrad.addColorStop(1, 'rgba(225, 29, 72, 0)');
          ctx.fillStyle = leakGrad;
          ctx.beginPath();
          ctx.arc(lx, ly, 30 * scale, 0, Math.PI * 2);
          ctx.fill();

          // Jagged pipe crack
          ctx.strokeStyle = '#fff1f2';
          ctx.lineWidth = 2.5 * Math.min(1.6, scale);
          ctx.beginPath();
          ctx.moveTo(lx - 10 * scale, ly - 16 * scale);
          ctx.lineTo(lx - 2 * scale, ly - 5 * scale);
          ctx.lineTo(lx + 7 * scale, ly + 4 * scale);
          ctx.lineTo(lx + 13 * scale, ly + 18 * scale);
          ctx.stroke();

          // Pressurized Water Jet Stream (curved parabolic jet to water floor)
          const jetGrad = ctx.createLinearGradient(lx, ly, splashX, splashY);
          jetGrad.addColorStop(0, 'rgba(224, 242, 254, 0.95)');
          jetGrad.addColorStop(0.5, 'rgba(56, 189, 248, 0.78)');
          jetGrad.addColorStop(1, 'rgba(14, 165, 233, 0.25)');
          ctx.strokeStyle = jetGrad;
          ctx.lineWidth = Math.max(2, 6 * scale);
          ctx.beginPath();
          ctx.moveTo(lx, ly);
          ctx.quadraticCurveTo(
            (lx + splashX) / 2 - 18 * scale,
            ly + 12 * scale + Math.sin(tick * 8) * 3,
            splashX,
            splashY
          );
          ctx.stroke();

          // High-speed spray droplets along the jet
          for (let s = 0; s < 26; s++) {
            const t = (tick * 2.4 + s * 0.13) % 1;
            const spread = ((s % 7) - 3) * 5.5 * scale * t;
            const ctrlX = (lx + splashX) / 2 - 18 * scale;
            const ctrlY = ly + 12 * scale;
            const px = (1 - t) * (1 - t) * lx + 2 * (1 - t) * t * ctrlX + t * t * splashX + spread;
            const py = (1 - t) * (1 - t) * ly + 2 * (1 - t) * t * ctrlY + t * t * splashY + Math.abs(spread) * 0.3;

            ctx.fillStyle = `rgba(186, 230, 253, ${(1 - t * 0.65) * 0.95})`;
            ctx.beginPath();
            ctx.arc(px, py, Math.max(1.2, 2.8 * scale * (1 - t * 0.4)), 0, Math.PI * 2);
            ctx.fill();
          }

          // Animated Splash Ripples on the water floor
          for (let rp = 0; rp < 3; rp++) {
            const rPhase = (tick * 1.8 + rp * 0.33) % 1;
            ctx.strokeStyle = `rgba(125, 211, 252, ${(1 - rPhase) * 0.85})`;
            ctx.lineWidth = 1.6;
            ctx.beginPath();
            ctx.ellipse(splashX, splashY, (8 + rPhase * 38) * scale, (3 + rPhase * 11) * scale, 0, 0, Math.PI * 2);
            ctx.stroke();
          }

          // Floating 3D Target Reticle & Telemetry Tag
          if (leakDz < 95) {
            ctx.strokeStyle = '#fb7185';
            ctx.lineWidth = 1.6;
            ctx.strokeRect(lx - 28 * scale, ly - 26 * scale, 56 * scale, 52 * scale);
            ctx.fillStyle = 'rgba(15, 23, 42, 0.82)';
            ctx.fillRect(lx - 115, ly - 48 * scale, 210, 22);
            ctx.fillStyle = '#fda4af';
            ctx.font = 'bold 12px monospace';
            ctx.fillText(`LEAK @ ${selectedPipe.leakPosM}m (-${selectedPipe.leakLossM3Hr} m³/h)`, lx - 108, ly - 33 * scale);
          }
        }
      }

      // 6. Center Camera Reticle
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.45)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(cx - 14, cy);
      ctx.lineTo(cx + 14, cy);
      ctx.moveTo(cx, cy - 14);
      ctx.lineTo(cx, cy + 14);
      ctx.stroke();

      animId = window.requestAnimationFrame(render);
    };

    animId = window.requestAnimationFrame(render);
    return () => window.cancelAnimationFrame(animId);
  }, [activeSubTab, selectedPipe]);

  return (
    <div className="space-y-6" data-testid="digital-twin-view">
      {/* Header + Sub-Tab Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-2xl bg-gradient-to-br from-slate-900 to-blue-700 flex items-center justify-center text-sky-300 shadow-sm">
            <Box className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">
              {isAr ? 'التوأم الرقمي 3D وحماية مصدر المياه' : '3D Pipe Digital Twin & Source Water Protection'}
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              {isAr
                ? 'فحص التسريبات ثلاثي الأبعاد داخل خطوط التوزيع + رادار كشف صرف المصانع والمزارع وإلقاء النفايات'
                : 'Interactive 3D pipe leak fly-through & upstream chemical-fingerprinting pollution radar'}
            </p>
          </div>
        </div>

        <div className="inline-flex rounded-2xl border border-sky-200 bg-white p-1 shadow-xs">
          <button
            type="button"
            onClick={() => setActiveSubTab('pipe3d')}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              activeSubTab === 'pipe3d'
                ? 'bg-slate-900 text-sky-300 shadow-xs'
                : 'text-slate-600 hover:bg-sky-50'
            }`}
          >
            <Box className="w-4 h-4" />
            <span>{isAr ? 'مستكشف التسريب 3D' : '3D Pipe Leak Explorer'}</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveSubTab('radar')}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              activeSubTab === 'radar'
                ? 'bg-slate-900 text-emerald-300 shadow-xs'
                : 'text-slate-600 hover:bg-sky-50'
            }`}
          >
            <Radar className="w-4 h-4" />
            <span>{isAr ? 'رادار النفايات والمصانع والمزارع' : 'Pollution & Dumping Radar'}</span>
          </button>
        </div>
      </div>

      {/* ================= SUB-TAB 1: 3D PIPE LEAK FLY-THROUGH ================= */}
      {activeSubTab === 'pipe3d' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Left Column: Pipe Selector + Crew Access Dispatch */}
          <div className="lg:col-span-4 space-y-4">
            <div className="rounded-3xl border border-sky-200 bg-white p-4 shadow-xs space-y-3">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                {isAr ? 'اختر الماسورة للدخول بوضع 3D' : 'Select Pipe to Enter 3D View'}
              </h2>
              {PIPE_LINES.map((pipe) => {
                const active = pipe.id === selectedPipe.id;
                return (
                  <button
                    key={pipe.id}
                    type="button"
                    onClick={() => handleSelectPipe(pipe)}
                    className={`w-full text-start rounded-2xl border p-3.5 transition-all ${
                      active
                        ? 'border-blue-500 bg-blue-50/70 ring-2 ring-blue-100'
                        : 'border-sky-100 bg-slate-50/60 hover:bg-sky-50'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-bold text-slate-900">{pipe.code}</span>
                      {pipe.hasLeak ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 text-rose-700 px-2 py-0.5 text-[10px] font-bold">
                          <AlertTriangle className="w-3 h-3" />
                          {isAr ? `تسريب @ ${pipe.leakPosM}م` : `Leak @ ${pipe.leakPosM}m`}
                        </span>
                      ) : (
                        <span className="rounded-full bg-emerald-100 text-emerald-700 px-2 py-0.5 text-[10px] font-bold">
                          {isAr ? 'سليم' : 'Healthy'}
                        </span>
                      )}
                    </div>
                    <div className="text-xs font-semibold text-slate-700 mt-1">
                      {isAr ? pipe.zoneAr : pipe.zoneEn}
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-slate-500 mt-1.5 font-mono">
                      <span>Ø {pipe.diameterMm}mm • {pipe.material}</span>
                      <span>ΔP {pipe.pressureDropBar} bar</span>
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Nearest Maintenance Access & Distance Panel */}
            <div className="rounded-3xl border border-slate-800 bg-slate-950 text-slate-100 p-5 shadow-md space-y-3">
              <div className="flex items-center gap-2 text-sky-400 text-xs font-bold">
                <Wrench className="w-4 h-4" />
                <span>{isAr ? 'أقرب نقطة وصول لفريق الصيانة' : 'Nearest Maintenance Access Point'}</span>
              </div>

              <div className="rounded-2xl bg-slate-900 border border-slate-800 p-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-slate-400">{isAr ? 'نقطة الدخول:' : 'Access Node:'}</span>
                  <span className="text-xs font-bold text-emerald-400 font-mono">{selectedPipe.nearestAccessCode}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-slate-400">{isAr ? 'المسافة من التسريب:' : 'Distance to Leak:'}</span>
                  <span className="text-sm font-bold text-amber-300 font-mono">
                    {isAr ? selectedPipe.nearestAccessDirAr : selectedPipe.nearestAccessDirEn}
                  </span>
                </div>
                <div className="pt-2 border-t border-slate-800 flex items-start gap-2 text-[11px] text-slate-300">
                  <MapPin className="w-3.5 h-3.5 text-sky-400 shrink-0 mt-0.5" />
                  <span>{isAr ? selectedPipe.landmarkAr : selectedPipe.landmarkEn}</span>
                </div>
              </div>

              {selectedPipe.hasLeak && (
                <div className="grid grid-cols-2 gap-2.5 text-center">
                  <div className="rounded-xl bg-rose-950/60 border border-rose-800/70 p-2.5">
                    <div className="text-[10px] text-rose-300">{isAr ? 'معدل الفاقد' : 'Estimated Loss'}</div>
                    <div className="text-sm font-bold text-rose-200 font-mono">{selectedPipe.leakLossM3Hr} m³/h</div>
                  </div>
                  <div className="rounded-xl bg-sky-950/60 border border-sky-800/70 p-2.5">
                    <div className="text-[10px] text-sky-300">{isAr ? 'الحساس الصوتي' : 'Acoustic Sensor'}</div>
                    <div className="text-sm font-bold text-sky-200 font-mono">{selectedPipe.acousticDb} dB</div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Right Column: Live 3D Canvas Viewport & Fullscreen Controls */}
          <div
            ref={viewportContainerRef}
            className={`lg:col-span-8 rounded-3xl border border-slate-800 bg-slate-950 p-4 shadow-lg flex flex-col gap-4 ${
              isFullscreen ? 'rounded-none border-0 h-screen w-screen p-5' : ''
            }`}
          >
            <div
              className={`relative rounded-2xl overflow-hidden border border-slate-800 bg-[#030811] ${
                isFullscreen ? 'flex-1 min-h-0' : 'h-[360px] sm:h-[430px]'
              }`}
            >
              <canvas ref={canvasRef} className="w-full h-full block" />

              {/* Top-Left HUD Overlay */}
              <div className="absolute top-3 start-3 rounded-xl bg-slate-950/80 backdrop-blur-xs border border-sky-500/30 px-3 py-2 text-[11px] font-mono text-sky-200 space-y-0.5">
                <div className="font-bold text-sky-400">SCADA 3D PIPE INSPECTOR // {selectedPipe.code}</div>
                <div>
                  {isAr ? 'موقع الكاميرا:' : 'CAMERA POS:'}{' '}
                  <span className="text-white font-bold">{Math.round(cameraM)} m</span> / {selectedPipe.lengthM} m
                </div>
                {distToLeak !== null && (
                  <div>
                    {isAr ? 'المسافة للتسريب:' : 'DIST TO LEAK:'}{' '}
                    <span className={isAtLeak ? 'text-rose-400 font-bold' : 'text-amber-300 font-bold'}>
                      {distToLeak > 0 ? `+${Math.round(distToLeak)} m` : `${Math.round(distToLeak)} m`}
                    </span>
                  </div>
                )}
              </div>

              {/* Top-Right Fullscreen Button */}
              <button
                type="button"
                onClick={toggleFullscreen}
                className="absolute top-3 end-3 inline-flex items-center gap-1.5 rounded-xl bg-slate-950/80 hover:bg-slate-900 border border-sky-500/40 px-3 py-2 text-xs font-bold text-sky-200 transition-all"
                title={isFullscreen ? (isAr ? 'تصغير الشاشة' : 'Exit Fullscreen') : (isAr ? 'ملء الشاشة' : 'Fullscreen')}
              >
                {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
                <span className="hidden sm:inline">
                  {isFullscreen ? (isAr ? 'تصغير' : 'Exit') : (isAr ? 'ملء الشاشة' : 'Fullscreen')}
                </span>
              </button>

              {/* Lock-On Leak Alert Banner */}
              {isAtLeak && (
                <div className="absolute bottom-3 inset-x-3 rounded-xl bg-rose-950/90 border border-rose-500/70 px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-rose-100">
                  <div className="flex items-center gap-2 font-bold">
                    <AlertTriangle className="w-4 h-4 text-rose-400 animate-pulse" />
                    <span>
                      {isAr
                        ? `تم الوصول لنقطة التسريب (${selectedPipe.leakPosM}م) — أقرب دخول: ${selectedPipe.nearestAccessCode} (${selectedPipe.nearestAccessDirAr})`
                        : `LEAK LOCK-ON (${selectedPipe.leakPosM}m) — Nearest Access: ${selectedPipe.nearestAccessCode} (${selectedPipe.nearestAccessDirEn})`}
                    </span>
                  </div>
                </div>
              )}
            </div>

            {/* Fly-Through Controls & Distance Scrubber */}
            <div className="flex flex-wrap items-center justify-between gap-3 px-1">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => setIsFlying((v) => !v)}
                  className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-bold text-white transition-all ${
                    isFlying ? 'bg-rose-600 hover:bg-rose-700' : 'bg-sky-600 hover:bg-sky-500'
                  }`}
                >
                  {isFlying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  <span>
                    {isFlying
                      ? isAr ? 'إيقاف الحركة' : 'Pause Fly-Through'
                      : isAr ? 'دخول ومشي تلقائي للتسريب' : 'Auto Fly-Through to Leak'}
                  </span>
                </button>

                {selectedPipe.hasLeak && (
                  <button
                    type="button"
                    onClick={() => {
                      setIsFlying(false);
                      setCameraM(Math.max(0, selectedPipe.leakPosM - 14));
                    }}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-amber-500/20 border border-amber-400/50 text-amber-300 hover:bg-amber-500/30 text-xs font-bold"
                  >
                    <Navigation className="w-3.5 h-3.5" />
                    <span>{isAr ? 'الوقوف عند التسريب فوراً' : 'Jump to Leak'}</span>
                  </button>
                )}

                <button
                  type="button"
                  onClick={() => {
                    setIsFlying(false);
                    setCameraM(0);
                  }}
                  className="p-2 rounded-full border border-slate-700 text-slate-300 hover:bg-slate-800"
                  title={isAr ? 'العودة لبداية الماسورة' : 'Reset to 0m'}
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="flex-1 min-w-[200px] flex items-center gap-3">
                <span className="text-[11px] font-mono text-slate-400">0m</span>
                <input
                  type="range"
                  min={0}
                  max={selectedPipe.lengthM - 10}
                  step={2}
                  value={cameraM}
                  onChange={(e) => {
                    setIsFlying(false);
                    setCameraM(Number(e.target.value));
                  }}
                  className="w-full accent-sky-400"
                />
                <span className="text-[11px] font-mono text-slate-400">{selectedPipe.lengthM}m</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ================= SUB-TAB 2: POLLUTION & DUMPING RADAR ================= */}
      {activeSubTab === 'radar' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Interactive Upstream Canal / River Radar Map */}
          <div className="lg:col-span-7 rounded-3xl border border-slate-800 bg-slate-950 p-5 shadow-lg space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-emerald-400 text-xs font-bold">
                <Radar className="w-4 h-4 animate-spin" style={{ animationDuration: '6s' }} />
                <span>
                  {isAr
                    ? 'رادار مجرى المياه الخام قبل مأخذ محطة الشرقية (نطاق 12 كم)'
                    : 'Upstream Raw-Water Corridor Radar — 12 km Before Sharqia Intake'}
                </span>
              </div>
              <span className="text-[10px] font-mono text-slate-400">
                {isAr ? 'اضغط على أي بؤرة لعرض البصمة الكيميائية' : 'Click any hotspot for chemical fingerprint'}
              </span>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#050d1a] p-2 overflow-hidden">
              <svg viewBox="0 0 860 280" className="w-full h-auto">
                {[120, 260, 400, 540, 680].map((x) => (
                  <line key={x} x1={x} y1={15} x2={x} y2={265} stroke="#1e293b" strokeDasharray="4 4" strokeWidth={1} />
                ))}
                <path
                  d="M 20 155 Q 200 120 380 150 T 760 142 L 835 142"
                  fill="none"
                  stroke="#0284c7"
                  strokeWidth={28}
                  strokeLinecap="round"
                  opacity={0.35}
                />
                <path
                  d="M 20 155 Q 200 120 380 150 T 760 142 L 835 142"
                  fill="none"
                  stroke="#38bdf8"
                  strokeWidth={3}
                  strokeDasharray="10 8"
                />

                <text x="65" y="255" fill="#64748b" fontSize="11" fontFamily="monospace">KM -10</text>
                <text x="295" y="255" fill="#64748b" fontSize="11" fontFamily="monospace">KM -7.5</text>
                <text x="520" y="255" fill="#64748b" fontSize="11" fontFamily="monospace">KM -4.0</text>
                <text x="735" y="255" fill="#38bdf8" fontSize="11" fontWeight="bold" fontFamily="monospace">INTAKE (0m)</text>

                <rect x="755" y="106" width="88" height="72" rx="14" fill="#0f172a" stroke="#38bdf8" strokeWidth={2} />
                <text x="799" y="138" textAnchor="middle" fill="#e0f2fe" fontSize="11" fontWeight="bold">SHARQIA</text>
                <text x="799" y="154" textAnchor="middle" fill="#38bdf8" fontSize="10" fontFamily="monospace">INTAKE</text>

                {POLLUTION_HOTSPOTS.map((hs) => {
                  const isSelected = hs.id === selectedHotspot.id;
                  const color =
                    hs.type === 'factory' ? '#f43f5e' : hs.type === 'farm' ? '#f59e0b' : '#a855f7';
                  return (
                    <g key={hs.id} onClick={() => setSelectedHotspotId(hs.id)} className="cursor-pointer">
                      <circle cx={hs.svgX} cy={hs.svgY} r={isSelected ? 26 : 18} fill={color} opacity={0.22}>
                        <animate attributeName="r" values="14;28;14" dur="2.2s" repeatCount="indefinite" />
                      </circle>
                      <circle
                        cx={hs.svgX}
                        cy={hs.svgY}
                        r={12}
                        fill="#0f172a"
                        stroke={color}
                        strokeWidth={isSelected ? 3.5 : 2}
                      />
                      <circle cx={hs.svgX} cy={hs.svgY} r={5} fill={color} />
                      <text
                        x={hs.svgX}
                        y={hs.svgY - 20}
                        textAnchor="middle"
                        fill="#f8fafc"
                        fontSize="10"
                        fontWeight="bold"
                        fontFamily="monospace"
                      >
                        KM -{hs.kmUpstream} ({hs.type.toUpperCase()})
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>

            <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-300 px-1">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-500" />
                {isAr ? 'صرف مصانع (COD / pH / معادن)' : 'Industrial Effluent (COD / pH)'}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-amber-500" />
                {isAr ? 'صرف مزارع وأسمدة (أمونيا / نترات)' : 'Farm Runoff (Ammonia / Nitrates)'}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-purple-500" />
                {isAr ? 'إلقاء نفايات متكرر (عكارة / انخفاض DO)' : 'Illegal Dumping (Turbidity / DO Drop)'}
              </span>
            </div>
          </div>

          {/* Right Column: Forensic Chemical Fingerprinting & Action Card */}
          <div className="lg:col-span-5 rounded-3xl border border-sky-200 bg-white p-5 shadow-xs space-y-4">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div
                  className={`h-10 w-10 rounded-2xl flex items-center justify-center text-white ${
                    selectedHotspot.type === 'factory'
                      ? 'bg-rose-600'
                      : selectedHotspot.type === 'farm'
                      ? 'bg-amber-600'
                      : 'bg-purple-600'
                  }`}
                >
                  {selectedHotspot.type === 'factory' ? (
                    <Factory className="w-5 h-5" />
                  ) : selectedHotspot.type === 'farm' ? (
                    <Sprout className="w-5 h-5" />
                  ) : (
                    <Trash2 className="w-5 h-5" />
                  )}
                </div>
                <div>
                  <div className="text-[11px] font-mono font-bold text-slate-500">
                    KM -{selectedHotspot.kmUpstream} • {isAr ? selectedHotspot.repeatCountAr : selectedHotspot.repeatCountEn}
                  </div>
                  <h2 className="text-sm font-bold text-slate-900">
                    {isAr ? selectedHotspot.nameAr : selectedHotspot.nameEn}
                  </h2>
                </div>
              </div>
            </div>

            <div className="rounded-2xl bg-slate-50 border border-slate-200 px-3.5 py-2.5 text-xs text-slate-700 font-medium">
              {isAr ? selectedHotspot.patternAr : selectedHotspot.patternEn}
            </div>

            <div className="space-y-3">
              <div className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4 text-blue-600" />
                <span>{isAr ? 'البصمة الكيميائية المكتشفة (دليل التصنيف)' : 'Detected Chemical Fingerprint'}</span>
              </div>

              {selectedHotspot.fingerprint.map((fp, idx) => (
                <div key={idx} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-700">{isAr ? fp.labelAr : fp.labelEn}</span>
                    <span className="font-mono font-bold text-rose-700">
                      {fp.value} <span className="text-[10px] text-slate-400 font-normal">({fp.normal})</span>
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-amber-500 to-rose-600"
                      style={{ width: `${fp.pct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="rounded-2xl border border-amber-200 bg-amber-50/80 p-3.5 text-xs text-amber-900 space-y-1">
              <div className="font-bold">{isAr ? 'الإجراء التشغيلي والبيئي المقترح:' : 'Recommended Operational & Legal Action:'}</div>
              <div>{isAr ? selectedHotspot.actionAr : selectedHotspot.actionEn}</div>
            </div>

            <button
              type="button"
              onClick={() =>
                navigate(
                  `/simulation?incidentRef=${encodeURIComponent(selectedHotspot.id.toUpperCase())}&village=${encodeURIComponent(
                    isAr ? selectedHotspot.nameAr : selectedHotspot.nameEn,
                  )}&turbidity=${selectedHotspot.simTurbidity}&ph=${selectedHotspot.simPh}`,
                )
              }
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-full bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 text-xs font-bold text-white shadow-md shadow-blue-500/20 transition-all"
            >
              <Waves className="w-4 h-4" />
              <span>
                {isAr
                  ? 'محاكاة تأثير التلوث وحساب جرعة الطوارئ في المحاكي'
                  : 'Simulate Pollution Surge & Emergency Dose'}
              </span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
