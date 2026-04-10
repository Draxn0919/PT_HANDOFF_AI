import { useState } from 'react';
import { Search, Plus, Edit2, Image as ImageIcon, MoreVertical } from 'lucide-react';

const mockProducts = [
  { id: 1, name: 'Hamburguesa Doble Queso', price: 12.99, category: 'Principales', image: '🍔', status: 'Activo' },
  { id: 2, name: 'Papas Fritas Grandes', price: 4.50, category: 'Acompañamientos', image: '🍟', status: 'Activo' },
  { id: 3, name: 'Bebida de Cola', price: 2.00, category: 'Bebidas', image: '🥤', status: 'Inactivo' },
];

export default function Catalog() {
  const [editingProduct, setEditingProduct] = useState(false);

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Gestión de Catálogo</h1>
          <p className="text-sm text-gray-500 mt-1">Administra tus productos, precios y disponibilidad.</p>
        </div>
        <button className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors shadow-sm shadow-blue-600/20">
          <Plus className="w-4 h-4" />
          Nuevo Producto
        </button>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        {/* Filters */}
        <div className="p-4 border-b border-gray-100 flex items-center justify-between bg-gray-50/50">
          <div className="relative w-72">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input 
              type="text" 
              placeholder="Buscar producto..." 
              className="w-full pl-9 pr-4 py-2 bg-white border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 outline-none transition-all"
            />
          </div>
          <div className="flex gap-2">
            <select className="py-2 px-3 bg-white border border-gray-200 rounded-lg text-sm outline-none">
              <option>Todas las categorías</option>
              <option>Principales</option>
              <option>Bebidas</option>
            </select>
          </div>
        </div>

        {/* Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-gray-600">
            <thead className="bg-gray-50/50 text-gray-500 font-medium">
              <tr>
                <th className="px-6 py-4 border-b border-gray-100">Producto</th>
                <th className="px-6 py-4 border-b border-gray-100">Categoría</th>
                <th className="px-6 py-4 border-b border-gray-100">Precio</th>
                <th className="px-6 py-4 border-b border-gray-100">Estado</th>
                <th className="px-6 py-4 border-b border-gray-100 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {mockProducts.map((product) => (
                <tr key={product.id} className="hover:bg-gray-50/50 transition-colors">
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-gray-100 flex items-center justify-center text-xl">
                        {product.image}
                      </div>
                      <span className="font-medium text-gray-900">{product.name}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4">{product.category}</td>
                  <td className="px-6 py-4 font-medium">${product.price.toFixed(2)}</td>
                  <td className="px-6 py-4">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      product.status === 'Activo' ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'
                    }`}>
                      {product.status}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button 
                      onClick={() => setEditingProduct(true)}
                      className="p-2 text-gray-400 hover:text-blue-600 transition-colors"
                    >
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button className="p-2 text-gray-400 hover:text-gray-600 transition-colors">
                      <MoreVertical className="w-4 h-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Slide-over Mock for Editing */}
      {editingProduct && (
        <div className="fixed inset-0 z-50 overflow-hidden">
          <div className="absolute inset-0 bg-gray-900/30 backdrop-blur-sm" onClick={() => setEditingProduct(false)} />
          <div className="absolute inset-y-0 right-0 max-w-md w-full flex">
            <div className="h-full w-full bg-white shadow-2xl flex flex-col pt-6">
              <div className="px-6 pb-6 border-b border-gray-100">
                <div className="flex items-center justify-between">
                  <h2 className="text-xl font-bold text-gray-900">Editar Producto</h2>
                  <button onClick={() => setEditingProduct(false)} className="text-gray-400 hover:text-gray-500">&times;</button>
                </div>
              </div>
              <div className="flex-1 overflow-y-auto p-6 space-y-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Nombre</label>
                  <input type="text" defaultValue="Hamburguesa Doble Queso" className="w-full px-3 py-2 border border-gray-200 rounded-lg outline-none focus:ring-2 focus:ring-blue-500" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Precio</label>
                  <div className="relative">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">$</span>
                    <input type="text" defaultValue="12.99" className="w-full pl-7 pr-3 py-2 border border-gray-200 rounded-lg outline-none focus:ring-2 focus:ring-blue-500" />
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Imagen</label>
                  <div className="border-2 border-dashed border-gray-200 rounded-xl p-8 flex flex-col items-center justify-center text-gray-500 hover:bg-gray-50 cursor-pointer transition-colors">
                    <ImageIcon className="w-8 h-8 mb-2" />
                    <span className="text-sm">Click para subir imagen</span>
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Configuración de Toppings</label>
                  <div className="p-4 border border-gray-200 rounded-lg mb-2 flex justify-between items-center bg-gray-50">
                    <div>
                      <p className="text-sm font-medium text-gray-900">Extra Queso</p>
                      <p className="text-xs text-gray-500">+$1.50</p>
                    </div>
                    <input type="checkbox" defaultChecked className="w-4 h-4 text-blue-600 rounded border-gray-300" />
                  </div>
                  <button className="text-sm text-blue-600 font-medium hover:text-blue-700">+ Añadir Topping</button>
                </div>
              </div>
              <div className="p-6 border-t border-gray-100 bg-gray-50 flex justify-end gap-3">
                <button onClick={() => setEditingProduct(false)} className="px-4 py-2 bg-white border border-gray-200 rounded-lg text-sm font-medium text-gray-600">Cancelar</button>
                <button onClick={() => setEditingProduct(false)} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium shadow-sm shadow-blue-600/20 transition-colors">Guardar Cambios</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
