import { useEffect, useState, useCallback } from 'react';
import {
  Rocket,
  LayoutDashboard,
  ShoppingBag,
  DollarSign,
  AlertTriangle,
  Calendar,
  LifeBuoy,
  PartyPopper,
} from 'lucide-react';

type Slide = {
  title: string;
  subtitle?: string;
  bullets?: string[];
  icon: typeof Rocket;
  accent: string;
};

const SLIDES: Slide[] = [
  {
    title: 'Bienvenida a Rappi Partners',
    subtitle: 'Handoff AI — Tu onboarding guiado, paso a paso.',
    bullets: [
      'Vamos a recorrer juntos las secciones clave del portal',
      'Puedes interrumpirme en cualquier momento con preguntas',
      'La sesión queda registrada para seguimiento posterior',
    ],
    icon: Rocket,
    accent: 'from-orange-500 to-pink-500',
  },
  {
    title: 'Dashboard',
    subtitle: 'Tu tablero de control diario',
    bullets: [
      'Ventas del día, órdenes completadas y tasa de aceptación',
      'Alertas del sistema con acciones pendientes',
      'Estado del catálogo y última sincronización',
    ],
    icon: LayoutDashboard,
    accent: 'from-blue-500 to-cyan-500',
  },
  {
    title: 'Catálogo',
    subtitle: 'Gestión de productos y disponibilidad',
    bullets: [
      'Alta, edición y pausado de productos',
      'Fotos, precios y tiempos de preparación',
      'Sincronización automática con la app de Rappi',
    ],
    icon: ShoppingBag,
    accent: 'from-emerald-500 to-green-500',
  },
  {
    title: 'Pagos y Liquidaciones',
    subtitle: 'Cuándo y cuánto recibes',
    bullets: [
      'Calendario de liquidaciones semanales',
      'Desglose de comisiones por pedido',
      'Historial descargable de pagos',
    ],
    icon: DollarSign,
    accent: 'from-yellow-500 to-amber-500',
  },
  {
    title: 'Disputas',
    subtitle: 'Resolución de reclamos de clientes',
    bullets: [
      'Revisión y respuesta a disputas abiertas',
      'Adjuntar evidencia (fotos, notas)',
      'Plazos de respuesta para evitar cargos automáticos',
    ],
    icon: AlertTriangle,
    accent: 'from-red-500 to-rose-500',
  },
  {
    title: 'Horarios',
    subtitle: 'Cuándo está abierto tu negocio',
    bullets: [
      'Horarios semanales y excepciones por día festivo',
      'Pausas temporales en caso de imprevistos',
      'Impacto directo en visibilidad dentro de la app',
    ],
    icon: Calendar,
    accent: 'from-purple-500 to-violet-500',
  },
  {
    title: 'Soporte',
    subtitle: 'Cómo pedirnos ayuda',
    bullets: [
      'Canales de contacto directo con Rappi',
      'Tiempos esperados de respuesta',
      'Base de conocimientos y preguntas frecuentes',
    ],
    icon: LifeBuoy,
    accent: 'from-indigo-500 to-blue-500',
  },
  {
    title: '¡Listos para operar!',
    subtitle: 'Próximos pasos',
    bullets: [
      'Verifica tu catálogo y horarios antes del lanzamiento',
      'Revisa el primer ciclo de liquidación',
      'Estamos a un mensaje de distancia si surge algo',
    ],
    icon: PartyPopper,
    accent: 'from-pink-500 to-fuchsia-500',
  },
];

function parseHashIndex(): number {
  // Formato esperado: "#/3"  → slide 3 (0-indexed)
  const match = window.location.hash.match(/^#\/(\d+)$/);
  if (!match) return 0;
  const idx = parseInt(match[1], 10);
  if (Number.isNaN(idx)) return 0;
  return Math.max(0, Math.min(SLIDES.length - 1, idx));
}

export default function Deck() {
  const [current, setCurrent] = useState<number>(() => parseHashIndex());

  const goTo = useCallback((idx: number) => {
    const clamped = Math.max(0, Math.min(SLIDES.length - 1, idx));
    setCurrent(clamped);
    window.location.hash = `#/${clamped}`;
  }, []);

  const next = useCallback(() => goTo(current + 1), [current, goTo]);
  const prev = useCallback(() => goTo(current - 1), [current, goTo]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
        e.preventDefault();
        next();
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault();
        prev();
      } else if (e.key === 'Home') {
        goTo(0);
      } else if (e.key === 'End') {
        goTo(SLIDES.length - 1);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [next, prev, goTo]);

  useEffect(() => {
    const onHash = () => setCurrent(parseHashIndex());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  const slide = SLIDES[current];
  const Icon = slide.icon;

  return (
    <div className="fixed inset-0 bg-gray-950 text-white flex flex-col">
      {/* Slide area */}
      <div className="flex-1 flex items-center justify-center p-12">
        <div className="w-full max-w-4xl">
          <div
            className={`inline-flex items-center justify-center w-20 h-20 rounded-2xl bg-gradient-to-br ${slide.accent} mb-8 shadow-lg`}
          >
            <Icon className="w-10 h-10 text-white" />
          </div>

          <h1 className="text-6xl font-bold leading-tight mb-4">{slide.title}</h1>

          {slide.subtitle && (
            <p className="text-2xl text-gray-300 mb-10">{slide.subtitle}</p>
          )}

          {slide.bullets && (
            <ul className="space-y-4 text-xl text-gray-200">
              {slide.bullets.map((b, i) => (
                <li key={i} className="flex items-start gap-4">
                  <span
                    className={`mt-2 w-2 h-2 rounded-full bg-gradient-to-br ${slide.accent} shrink-0`}
                  />
                  <span>{b}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Footer: progreso + navegación */}
      <div className="border-t border-gray-800 px-8 py-4 flex items-center justify-between">
        <div className="text-sm text-gray-500 font-mono">
          {current + 1} / {SLIDES.length}
        </div>

        <div className="flex gap-2">
          {SLIDES.map((_, i) => (
            <button
              key={i}
              onClick={() => goTo(i)}
              aria-label={`Ir a diapositiva ${i + 1}`}
              className={`h-1.5 rounded-full transition-all ${
                i === current ? 'w-8 bg-white' : 'w-4 bg-gray-700 hover:bg-gray-600'
              }`}
            />
          ))}
        </div>

        <div className="flex gap-2">
          <button
            onClick={prev}
            disabled={current === 0}
            className="px-4 py-2 text-sm rounded-lg bg-gray-800 hover:bg-gray-700 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          >
            ← Anterior
          </button>
          <button
            onClick={next}
            disabled={current === SLIDES.length - 1}
            className="px-4 py-2 text-sm rounded-lg bg-white text-gray-900 hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          >
            Siguiente →
          </button>
        </div>
      </div>
    </div>
  );
}
