import { NavLink, Outlet } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Store, 
  Wallet, 
  AlertOctagon, 
  Clock, 
  HeadphonesIcon,
  Bell,
  Search,
  UserCircle
} from 'lucide-react';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Gestión de Catálogo', href: '/catalog', icon: Store },
  { name: 'Pagos y Finanzas', href: '/payments', icon: Wallet },
  { name: 'Disputas', href: '/disputes', icon: AlertOctagon },
  { name: 'Configuración de Horarios', href: '/schedules', icon: Clock },
  { name: 'Soporte Técnico', href: '/support', icon: HeadphonesIcon },
];

export default function Layout() {
  return (
    <div className="flex h-screen bg-gray-50 font-sans">
      {/* Sidebar - Dark theme */}
      <aside className="w-64 bg-slate-900 text-white flex flex-col shrink-0">
        <div className="p-6 flex items-center justify-center border-b border-slate-800">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-blue-500 rounded-lg flex items-center justify-center">
              <span className="font-bold text-lg">P</span>
            </div>
            <span className="text-xl font-bold tracking-tight">Portal Partners</span>
          </div>
        </div>
        
        <nav className="flex-1 px-4 py-6 space-y-1 overflow-y-auto">
          {navigation.map((item) => (
            <NavLink
              key={item.name}
              to={item.href}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200 ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-900/20'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`
              }
            >
              <item.icon className="w-5 h-5" />
              <span className="font-medium text-sm">{item.name}</span>
            </NavLink>
          ))}
        </nav>
        
        <div className="p-4 border-t border-slate-800">
          <div className="flex items-center gap-3 px-3 py-2">
            <UserCircle className="w-8 h-8 text-slate-400" />
            <div>
              <p className="text-sm font-medium">Mi Restaurante</p>
              <p className="text-xs text-slate-400">ID: #4829</p>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header */}
        <header className="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-8 shrink-0">
          <div className="flex items-center text-gray-400 focus-within:text-gray-600 w-96 relative">
            <Search className="w-4 h-4 absolute left-3" />
            <input 
              type="text" 
              placeholder="Buscar órdenes, productos..." 
              className="w-full pl-10 pr-4 py-2 border-none bg-gray-100 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 outline-none transition-all"
            />
          </div>
          
          <div className="flex items-center gap-4">
            <button className="relative p-2 text-gray-400 hover:text-gray-600 transition-colors">
              <Bell className="w-5 h-5" />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-red-500 rounded-full border-2 border-white"></span>
            </button>
            <div className="flex items-center gap-2 pl-4 border-l border-gray-200">
              <span className="w-2 h-2 rounded-full bg-green-500 shadow-sm shadow-green-500/50"></span>
              <span className="text-sm font-medium text-gray-700">Restaurante Abierto</span>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <div className="flex-1 overflow-auto p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
