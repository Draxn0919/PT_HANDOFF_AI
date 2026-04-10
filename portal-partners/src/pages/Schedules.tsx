import { useState } from 'react';
import { Save, AlertCircle } from 'lucide-react';

const daysOfWeek = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'];

export default function Schedules() {
  const [schedules, setSchedules] = useState(
    daysOfWeek.map((day) => ({
      day,
      active: day !== 'Domingo',
      open: '08:00',
      close: '22:00',
    }))
  );

  const toggleDay = (idx: number) => {
    const newSchedules = [...schedules];
    newSchedules[idx].active = !newSchedules[idx].active;
    setSchedules(newSchedules);
  };

  const updateTime = (idx: number, type: 'open' | 'close', value: string) => {
    const newSchedules = [...schedules];
    newSchedules[idx][type] = value;
    setSchedules(newSchedules);
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Configuración de Horarios</h1>
        <p className="text-sm text-gray-500 mt-1">Define los días y horas en los que tu negocio estará disponible en la plataforma.</p>
      </div>

      <div className="bg-blue-50 border border-blue-100 rounded-xl p-4 flex gap-3 text-blue-800 text-sm">
        <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
        <p>Los cambios en el horario pueden tardar hasta 15 minutos en reflejarse en la aplicación de los usuarios. Recuerda actualizar los horarios en días festivos para evitar órdenes no atendidas.</p>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-100">
        <div className="p-6 border-b border-gray-100 flex justify-between items-center">
          <h2 className="text-lg font-bold text-gray-900">Horario Regular</h2>
          <button className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors shadow-sm shadow-blue-600/20">
            <Save className="w-4 h-4" />
            Guardar Cambios
          </button>
        </div>
        
        <div className="divide-y divide-gray-50">
          {schedules.map((schedule, idx) => (
            <div key={schedule.day} className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-gray-50/50 transition-colors">
              <div className="flex items-center gap-4 w-40">
                <button 
                  onClick={() => toggleDay(idx)}
                  className={`w-10 h-5 rounded-full relative transition-colors ${schedule.active ? 'bg-blue-600' : 'bg-gray-300'}`}
                >
                  <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-all shadow-sm ${schedule.active ? 'left-5' : 'left-0.5'}`}></span>
                </button>
                <span className={`font-medium ${schedule.active ? 'text-gray-900' : 'text-gray-400'}`}>{schedule.day}</span>
              </div>
              
              {schedule.active ? (
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-gray-500">Apertura</span>
                    <input 
                      type="time" 
                      value={schedule.open}
                      onChange={(e) => updateTime(idx, 'open', e.target.value)}
                      className="px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-blue-500 bg-white"
                    />
                  </div>
                  <span className="text-gray-400">-</span>
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-gray-500">Cierre</span>
                    <input 
                      type="time" 
                      value={schedule.close}
                      onChange={(e) => updateTime(idx, 'close', e.target.value)}
                      className="px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-blue-500 bg-white"
                    />
                  </div>
                </div>
              ) : (
                <div className="flex-1 text-center sm:text-left sm:pl-10">
                  <span className="text-sm text-gray-400 font-medium bg-gray-100 px-3 py-1 rounded-full">Cerrado</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
