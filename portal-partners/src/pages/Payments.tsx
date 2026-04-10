import { DollarSign, Calendar, ArrowUpRight, ArrowDownRight, Download } from 'lucide-react';

const transactions = [
  { id: 'TRX-9382', date: '10 Abr 2026', type: 'Ingreso', amount: 45.50, orderId: '#ORD-1029', status: 'Completado' },
  { id: 'TRX-9381', date: '10 Abr 2026', type: 'Ingreso', amount: 32.00, orderId: '#ORD-1028', status: 'Completado' },
  { id: 'TRX-9380', date: '09 Abr 2026', type: 'Ajuste', amount: -5.00, orderId: 'N/A', status: 'Deducido' },
  { id: 'TRX-9379', date: '09 Abr 2026', type: 'Ingreso', amount: 112.50, orderId: '#ORD-1027', status: 'Completado' },
];

export default function Payments() {
  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Pagos y Finanzas</h1>
          <p className="text-sm text-gray-500 mt-1">Control de ingresos, balances y fechas de depósito.</p>
        </div>
        <button className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-200 text-gray-600 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors shadow-sm">
          <Download className="w-4 h-4" />
          Exportar Estado
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Balance Card */}
        <div className="bg-gradient-to-br from-slate-900 to-slate-800 rounded-xl p-8 shadow-lg text-white relative overflow-hidden">
          <div className="absolute top-0 right-0 p-8 opacity-10">
            <DollarSign className="w-32 h-32" />
          </div>
          <p className="text-slate-300 font-medium mb-1">Balance Disponible</p>
          <h2 className="text-5xl font-bold tracking-tight mb-6">$3,450.75</h2>
          
          <div className="pt-6 border-t border-slate-700/50 flex items-center justify-between">
            <div>
              <p className="text-sm text-slate-400">Próximo pago programado</p>
              <div className="flex items-center gap-2 mt-1">
                <Calendar className="w-4 h-4 text-blue-400" />
                <span className="font-medium">Viernes, 17 Abr</span>
              </div>
            </div>
            <span className="font-bold text-xl text-blue-400">$2,100.00</span>
          </div>
        </div>

        {/* History Summary */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h3 className="text-lg font-bold text-gray-900 mb-4">Resumen Semanal</h3>
          <div className="space-y-4">
            <div className="flex justify-between items-center p-4 bg-green-50 rounded-lg border border-green-100">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-green-100 rounded-lg">
                  <ArrowUpRight className="w-5 h-5 text-green-600" />
                </div>
                <div>
                  <p className="font-medium text-green-900">Ingresos Totales</p>
                  <p className="text-sm text-green-700">Del 4 Abr al 10 Abr</p>
                </div>
              </div>
              <span className="text-lg font-bold text-green-700">+$3,600.00</span>
            </div>
            <div className="flex justify-between items-center p-4 bg-orange-50 rounded-lg border border-orange-100">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-orange-100 rounded-lg">
                  <ArrowDownRight className="w-5 h-5 text-orange-600" />
                </div>
                <div>
                  <p className="font-medium text-orange-900">Deducciones/Reembolsos</p>
                  <p className="text-sm text-orange-700">-3 órdenes canceladas</p>
                </div>
              </div>
              <span className="text-lg font-bold text-orange-700">-$149.25</span>
            </div>
          </div>
        </div>
      </div>

      {/* Transactions Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden mt-8">
        <div className="p-6 border-b border-gray-100">
          <h3 className="text-lg font-bold text-gray-900">Historial de Transacciones</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-gray-600">
            <thead className="bg-gray-50/50 text-gray-500 font-medium border-b border-gray-100">
              <tr>
                <th className="px-6 py-4">ID Transacción</th>
                <th className="px-6 py-4">Fecha</th>
                <th className="px-6 py-4">Tipo</th>
                <th className="px-6 py-4">Orden Relacionada</th>
                <th className="px-6 py-4">Estado</th>
                <th className="px-6 py-4 text-right">Monto</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {transactions.map((trx) => (
                <tr key={trx.id} className="hover:bg-gray-50/50 transition-colors">
                  <td className="px-6 py-4 font-medium text-gray-900">{trx.id}</td>
                  <td className="px-6 py-4">{trx.date}</td>
                  <td className="px-6 py-4">
                    <span className={`inline-flex items-center gap-1.5 ${trx.type === 'Ingreso' ? 'text-green-600' : 'text-orange-600'}`}>
                      {trx.type === 'Ingreso' ? <ArrowUpRight className="w-4 h-4" /> : <ArrowDownRight className="w-4 h-4" />}
                      {trx.type}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-blue-600 hover:underline cursor-pointer">{trx.orderId}</td>
                  <td className="px-6 py-4">
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-700">
                      {trx.status}
                    </span>
                  </td>
                  <td className={`px-6 py-4 text-right font-bold ${trx.amount > 0 ? 'text-gray-900' : 'text-orange-600'}`}>
                    {trx.amount > 0 ? '+' : ''}${Math.abs(trx.amount).toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
