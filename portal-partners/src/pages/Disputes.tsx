import { useState } from 'react';
import { Search, ChevronRight, FileText, CheckCircle } from 'lucide-react';

export default function Disputes() {
  const [step, setStep] = useState(1);
  const [selectedOrder, setSelectedOrder] = useState<string | null>(null);

  const mockOrders = ['#ORD-1028', '#ORD-1025', '#ORD-0994'];

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Disputas</h1>
        <p className="text-sm text-gray-500 mt-1">Reporta un problema con una orden o solicita una revisión de cobro.</p>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        {/* Progress Bar */}
        <div className="flex border-b border-gray-100 bg-gray-50/50">
          <div className={`flex-1 p-4 flex items-center justify-center gap-2 border-r border-gray-100 ${step >= 1 ? 'text-blue-600 font-medium bg-white' : 'text-gray-400'}`}>
            <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs ${step >= 1 ? 'bg-blue-100' : 'bg-gray-100'}`}>1</div>
            <span className="hidden sm:inline">Seleccionar Orden</span>
          </div>
          <div className={`flex-1 p-4 flex items-center justify-center gap-2 border-r border-gray-100 ${step >= 2 ? 'text-blue-600 font-medium bg-white' : 'text-gray-400'}`}>
            <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs ${step >= 2 ? 'bg-blue-100' : 'bg-gray-100'}`}>2</div>
            <span className="hidden sm:inline">Motivo</span>
          </div>
          <div className={`flex-1 p-4 flex items-center justify-center gap-2 border-r border-gray-100 ${step >= 3 ? 'text-blue-600 font-medium bg-white' : 'text-gray-400'}`}>
            <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs ${step >= 3 ? 'bg-blue-100' : 'bg-gray-100'}`}>3</div>
            <span className="hidden sm:inline">Evidencia</span>
          </div>
        </div>

        <div className="p-8">
          {step === 1 && (
            <div className="space-y-6 animate-in fade-in zoom-in-95 duration-200">
              <h2 className="text-lg font-bold text-gray-900">Paso 1: ¿De qué orden estamos hablando?</h2>
              
              <div className="relative">
                <Search className="w-5 h-5 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                <input 
                  type="text" 
                  placeholder="Buscar por ID de orden..." 
                  className="w-full pl-10 pr-4 py-3 bg-white border border-gray-200 rounded-lg outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="space-y-3">
                <p className="text-sm font-medium text-gray-500">Órdenes recientes con posibles ajustes</p>
                {mockOrders.map((order) => (
                  <label key={order} className={`flex items-center justify-between p-4 border rounded-xl cursor-pointer transition-all ${selectedOrder === order ? 'border-blue-500 bg-blue-50 ring-1 ring-blue-500' : 'border-gray-200 hover:border-blue-300'}`}>
                    <div className="flex items-center gap-4">
                      <input 
                        type="radio" 
                        name="order" 
                        className="w-4 h-4 text-blue-600"
                        checked={selectedOrder === order}
                        onChange={() => setSelectedOrder(order)}
                      />
                      <div>
                        <p className="font-bold text-gray-900">{order}</p>
                        <p className="text-sm text-gray-500">Cliente reportó falta de ítem</p>
                      </div>
                    </div>
                    <span className="text-orange-600 font-medium tracking-tight">Deducción: -$12.50</span>
                  </label>
                ))}
              </div>

              <div className="flex justify-end pt-4">
                <button 
                  onClick={() => setStep(2)}
                  disabled={!selectedOrder}
                  className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:opacity-50"
                >
                  Continuar <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-6 animate-in fade-in slide-in-from-right-4 duration-200">
              <h2 className="text-lg font-bold text-gray-900">Paso 2: ¿Cuál es el motivo de la disputa?</h2>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {['Empaqué la orden completa', 'El repartidor dañó el paquete', 'Tiempo de espera erróneo', 'Otro motivo'].map((reason) => (
                  <label key={reason} className="flex items-start gap-3 p-4 border border-gray-200 rounded-xl cursor-pointer hover:border-blue-500 transition-colors">
                    <input type="radio" name="reason" className="mt-0.5 w-4 h-4 text-blue-600" />
                    <span className="font-medium text-gray-700">{reason}</span>
                  </label>
                ))}
              </div>

              <div className="flex justify-between pt-4">
                <button onClick={() => setStep(1)} className="px-6 py-2.5 border border-gray-200 text-gray-600 rounded-lg font-medium hover:bg-gray-50">Volver</button>
                <button onClick={() => setStep(3)} className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700">Continuar <ChevronRight className="w-4 h-4" /></button>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-6 animate-in fade-in slide-in-from-right-4 duration-200">
              <h2 className="text-lg font-bold text-gray-900">Paso 3: Descripción y Evidencia (Opcional)</h2>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Cuéntanos más detalles</label>
                <textarea 
                  rows={4} 
                  placeholder="El repartidor recogió ambas bolsas certificadas..."
                  className="w-full p-4 border border-gray-200 rounded-xl outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                ></textarea>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Adjuntar Fotografía</label>
                <div className="border-2 border-dashed border-gray-200 rounded-xl p-8 flex flex-col items-center justify-center text-gray-500 hover:bg-gray-50 cursor-pointer transition-colors group">
                  <FileText className="w-8 h-8 mb-2 group-hover:text-blue-500 transition-colors" />
                  <span className="text-sm font-medium">Click para subir foto de la cámara/ticket</span>
                  <span className="text-xs mt-1 text-gray-400">JPG, PNG (Max. 5MB)</span>
                </div>
              </div>

              <div className="flex justify-between pt-4 border-t border-gray-100">
                <button onClick={() => setStep(2)} className="px-6 py-2.5 border border-gray-200 text-gray-600 rounded-lg font-medium hover:bg-gray-50">Volver</button>
                <button onClick={() => setStep(4)} className="flex items-center gap-2 px-6 py-2.5 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 shadow-sm shadow-green-600/20">
                  <CheckCircle className="w-4 h-4" /> Enviar Disputa
                </button>
              </div>
            </div>
          )}

          {step === 4 && (
            <div className="text-center py-12 animate-in zoom-in duration-300">
              <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
                <CheckCircle className="w-10 h-10 text-green-500" />
              </div>
              <h2 className="text-2xl font-bold text-gray-900 mb-2">¡Disputa enviada exitosamente!</h2>
              <p className="text-gray-500 max-w-md mx-auto mb-8">Hemos recibido tu caso y nuestro equipo lo revisará. Recibirás una respuesta en un plazo de 24 a 48 horas en la sección de notificaciones.</p>
              <button onClick={() => { setStep(1); setSelectedOrder(null); }} className="px-6 py-2.5 border border-gray-200 text-gray-600 rounded-lg font-medium hover:bg-gray-50">
                Volver a Disputas
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
