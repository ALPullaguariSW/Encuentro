import React, { useState, useEffect } from 'react';
import { 
  MagnifyingGlassIcon, 
  FunnelIcon,
  MapPinIcon,
  CalendarIcon,
  UserGroupIcon,
  StarIcon
} from '@heroicons/react/24/outline';

const Events = () => {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');

  const categories = [
    { id: 'all', name: 'Todos', color: 'bg-gray-500' },
    { id: 'technology', name: 'Tecnología', color: 'bg-blue-500' },
    { id: 'business', name: 'Negocios', color: 'bg-green-500' },
    { id: 'culture', name: 'Cultura', color: 'bg-purple-500' },
    { id: 'sports', name: 'Deportes', color: 'bg-orange-500' },
    { id: 'education', name: 'Educación', color: 'bg-indigo-500' }
  ];

  useEffect(() => {
    // Simular carga de datos
    setTimeout(() => {
      setEvents([
        {
          id: 1,
          title: 'Conferencia de Tecnología 2024',
          description: 'La conferencia más importante del año sobre las últimas tendencias en tecnología.',
          category: 'technology',
          date: '2024-02-15',
          time: '09:00',
          location: 'Centro de Convenciones Quito',
          attendees: 45,
          maxAttendees: 100,
          price: 50.00,
          image: 'https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=400&h=250&fit=crop',
          rating: 4.8,
          featured: true
        },
        {
          id: 2,
          title: 'Workshop de Marketing Digital',
          description: 'Aprende las estrategias más efectivas de marketing digital para tu negocio.',
          category: 'business',
          date: '2024-02-20',
          time: '14:00',
          location: 'Hotel Hilton Colón',
          attendees: 28,
          maxAttendees: 50,
          price: 75.00,
          image: 'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=400&h=250&fit=crop',
          rating: 4.6,
          featured: false
        },
        {
          id: 3,
          title: 'Festival de Cine Independiente',
          description: 'Disfruta de las mejores películas independientes del año.',
          category: 'culture',
          date: '2024-02-25',
          time: '19:00',
          location: 'Cinemateca Nacional',
          attendees: 120,
          maxAttendees: 200,
          price: 25.00,
          image: 'https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=400&h=250&fit=crop',
          rating: 4.9,
          featured: true
        },
        {
          id: 4,
          title: 'Maratón Urbana Quito',
          description: 'Participa en la carrera más importante de la ciudad.',
          category: 'sports',
          date: '2024-03-01',
          time: '07:00',
          location: 'Parque La Carolina',
          attendees: 500,
          maxAttendees: 1000,
          price: 30.00,
          image: 'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=250&fit=crop',
          rating: 4.7,
          featured: false
        }
      ]);
      setLoading(false);
    }, 1000);
  }, []);

  const filteredEvents = events.filter(event => {
    const matchesSearch = event.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         event.description.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCategory = selectedCategory === 'all' || event.category === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="text-center">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          Descubre Eventos Increíbles
        </h1>
        <p className="text-xl text-gray-600 max-w-2xl mx-auto">
          Encuentra y participa en los mejores eventos de tu ciudad. Desde conferencias hasta festivales, 
          hay algo para todos.
        </p>
      </div>

      {/* Search and Filters */}
      <div className="flex flex-col lg:flex-row gap-4">
        <div className="flex-1 relative">
          <MagnifyingGlassIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
          <input
            type="text"
            placeholder="Buscar eventos..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
        </div>
        
        <div className="flex gap-2 overflow-x-auto pb-2 lg:pb-0">
          {categories.map((category) => (
            <button
              key={category.id}
              onClick={() => setSelectedCategory(category.id)}
              className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors duration-200 ${
                selectedCategory === category.id
                  ? `${category.color} text-white`
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {category.name}
            </button>
          ))}
        </div>
      </div>

      {/* Events Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredEvents.map((event) => (
          <div key={event.id} className="card hover:shadow-lg transition-shadow duration-300">
            {/* Event Image */}
            <div className="relative mb-4">
              <img
                src={event.image}
                alt={event.title}
                className="w-full h-48 object-cover rounded-lg"
              />
              {event.featured && (
                <div className="absolute top-2 left-2 bg-yellow-500 text-white px-2 py-1 rounded-full text-xs font-medium">
                  Destacado
                </div>
              )}
              <div className="absolute top-2 right-2 bg-white bg-opacity-90 rounded-full px-2 py-1 flex items-center">
                <StarIcon className="h-4 w-4 text-yellow-500 mr-1" />
                <span className="text-sm font-medium">{event.rating}</span>
              </div>
            </div>

            {/* Event Info */}
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <span className={`inline-block w-3 h-3 rounded-full ${
                  categories.find(c => c.id === event.category)?.color
                }`}></span>
                <span className="text-sm text-gray-600 capitalize">
                  {categories.find(c => c.id === event.category)?.name}
                </span>
              </div>

              <h3 className="text-xl font-semibold text-gray-900 line-clamp-2">
                {event.title}
              </h3>

              <p className="text-gray-600 text-sm line-clamp-2">
                {event.description}
              </p>

              <div className="space-y-2">
                <div className="flex items-center text-sm text-gray-600">
                  <CalendarIcon className="h-4 w-4 mr-2" />
                  {new Date(event.date).toLocaleDateString('es-ES', { 
                    weekday: 'long', 
                    year: 'numeric', 
                    month: 'long', 
                    day: 'numeric' 
                  })}
                </div>

                <div className="flex items-center text-sm text-gray-600">
                  <MapPinIcon className="h-4 w-4 mr-2" />
                  {event.location}
                </div>

                <div className="flex items-center text-sm text-gray-600">
                  <UserGroupIcon className="h-4 w-4 mr-2" />
                  {event.attendees} / {event.maxAttendees} asistentes
                </div>
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-gray-200">
                <span className="text-2xl font-bold text-primary-600">
                  ${event.price}
                </span>
                <button className="btn-primary">
                  Ver Detalles
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {filteredEvents.length === 0 && (
        <div className="text-center py-12">
          <div className="w-24 h-24 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <FunnelIcon className="h-12 w-12 text-gray-400" />
          </div>
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            No se encontraron eventos
          </h3>
          <p className="text-gray-600">
            Intenta ajustar tus filtros de búsqueda o crear un nuevo evento.
          </p>
        </div>
      )}
    </div>
  );
};

export default Events;
