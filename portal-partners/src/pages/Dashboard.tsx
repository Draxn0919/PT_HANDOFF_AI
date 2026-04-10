import { TrendingUp, ShoppingBag, CheckCircle2, AlertCircle, RefreshCw } from 'lucide-react';

export default function Dashboard() {
  const stats = [
    { name: 'Ventas del Día', value: '$1,245.00', change: '+12.5%', icon: TrendingUp, color: 'text-green-600', bg: 'bg-green-100' },
    { name: 'Órdenes Completadas', value: '48', change: '+4.2%', icon: ShoppingBag, color: 'text-blue-600', bg: 'bg-blue-100' },
    { name: 'Tasa de Aceptación', value: '98.5%', change: '+1.1%', icon: CheckCircle2, color: 'text-purple-600', bg: 'bg-purple-100' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">Resumen del rendimiento de tu negocio hoy.</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="px-4 py-2 bg-white border border-gray-200 text-gray-600 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors shadow-sm">
            Descargar Reporte
          </button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {stats.map((stat) => (
          <div key={stat.name} className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 transition-all hover:shadow-md">
            <div className="flex justify-between items-start">
              <div>
                <p className="text-sm font-medium text-gray-500">{stat.name}</p>
                <p className="text-3xl font-bold text-gray-900 mt-2">{stat.value}</p>
              </div>
              <div className={`p-3 rounded-lg ${stat.bg}`}>
                <stat.icon className={`w-6 h-6 ${stat.color}`} />
              </div>
            </div>
            <div className="mt-4 flex items-center gap-2">
              <span className="text-sm font-medium text-green-600">{stat.change}</span>
              <span className="text-sm text-gray-400">vs ayer</span>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* System Alerts */}
        <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-bold text-gray-900">Alertas del Sistema</h2>
            <button className="text-sm text-blue-600 font-medium hover:text-blue-700">Ver todas</button>
          </div>
          <div className="space-y-4">
            <div className="flex p-4 bg-orange-50 rounded-lg border border-orange-100 gap-4">
              <AlertCircle className="w-6 h-6 text-orange-500 shrink-0" />
              <div>
                <h3 className="text-sm font-bold text-orange-800">Actualización de horarios festivos</h3>
                <p className="text-sm text-orange-600 mt-1">Por favor verifica tus horarios de operación para este fin de semana festivo. Tienes hasta mañana para actualizarlos.</p>
              </div>
            </div>
            <div className="flex p-4 bg-blue-50 rounded-lg border border-blue-100 gap-4">
              <RefreshCw className="w-6 h-6 text-blue-500 shrink-0" />
              <div>
                <h3 className="text-sm font-bold text-blue-800">Nueva función disponible</h3>
                <p className="text-sm text-blue-600 mt-1">Ahora puedes configurar tiempos de preparación dinámicos desde la configuración.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Catalog Update */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h2 className="text-lg font-bold text-gray-900 mb-6">Estado del Catálogo</h2>
          <div className="flex flex-col items-center justify-center text-center py-6">
            <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center mb-4">
              <CheckCircle2 className="w-8 h-8 text-green-500" />
            </div>
            <h3 className="text-base font-bold text-gray-900">Catálogo Actualizado</h3>
            <p className="text-sm text-gray-500 mt-2">Última sincronización: Hoy, 08:30 AM</p>
            <button className="mt-6 w-full py-2 bg-white border border-gray-200 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors">
              Gestionar Productos
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
