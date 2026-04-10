import { ShieldCheck, MonitorPlay, Activity, Server, Database } from 'lucide-react';

export default function Support() {
  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Soporte Técnico y Diagnóstico</h1>
        <p className="text-sm text-gray-500 mt-1">Verifica el estado del sistema o facilita el acceso al agente de soporte.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Support Access */}
        <div className="bg-gradient-to-br from-blue-700 to-blue-900 rounded-xl p-8 text-white relative overflow-hidden shadow-lg h-full">
          <div className="absolute -right-4 -bottom-4 opacity-10">
            <MonitorPlay className="w-48 h-48" />
          </div>
          
          <div className="relative z-10">
            <ShieldCheck className="w-10 h-10 text-blue-300 mb-4" />
            <h2 className="text-2xl font-bold mb-2">Sesión de Soporte</h2>
            <p className="text-blue-100 text-sm mb-8 leading-relaxed">
              Si estás en línea con un agente, por favor asegúrate de estar utilizando 
              <strong> Google Chrome</strong> para una experiencia óptima y poder compartir pantalla si es necesario.
            </p>

            <div className="bg-white/10 backdrop-blur-md border border-white/20 rounded-xl p-4 mb-6">
              <p className="text-sm text-blue-100 mb-1">Código de verificación para el agente</p>
              <p className="text-3xl font-mono tracking-[0.2em] font-bold">842-991</p>
            </div>

            <button className="w-full py-3 bg-white text-blue-900 rounded-xl font-bold hover:bg-blue-50 transition-colors shadow-lg">
              Iniciar Diagnóstico Remoto
            </button>
          </div>
        </div>

        {/* System Checklist */}
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6 flex flex-col">
          <h2 className="text-lg font-bold text-gray-900 mb-6 flex items-center gap-2">
            <Activity className="w-5 h-5 text-gray-500" />
            Estado del Sistema Local
          </h2>
          
          <div className="space-y-4 flex-1">
            <div className="flex items-start gap-4 p-4 rounded-lg bg-green-50 border border-green-100">
              <div className="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center shrink-0">
                <div className="w-3 h-3 rounded-full bg-green-500"></div>
              </div>
              <div>
                <p className="font-bold text-green-900">Conexión a Internet</p>
                <p className="text-sm text-green-700 mt-0.5">Estable (Latencia: 24ms)</p>
              </div>
            </div>

            <div className="flex items-start gap-4 p-4 rounded-lg bg-green-50 border border-green-100">
              <div className="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center shrink-0 text-green-600">
                <Server className="w-4 h-4" />
              </div>
              <div>
                <p className="font-bold text-green-900">Servidores de Recepción</p>
                <p className="text-sm text-green-700 mt-0.5">Operacional</p>
              </div>
            </div>

            <div className="flex items-start gap-4 p-4 rounded-lg border border-gray-100">
              <div className="w-8 h-8 rounded-full bg-blue-50 flex items-center justify-center shrink-0 text-blue-600">
                <Database className="w-4 h-4" />
              </div>
              <div>
                <p className="font-bold text-gray-900">Estado de Sincronización</p>
                <p className="text-sm text-gray-500 mt-0.5">Última sync: Hace 2 min</p>
                <button className="text-sm text-blue-600 font-medium mt-2 hover:text-blue-700">Forzar sincronización</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
