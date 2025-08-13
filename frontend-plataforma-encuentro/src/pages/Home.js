import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { 
  CalendarIcon, 
  UserGroupIcon, 
  MapPinIcon, 
  TicketIcon,
  ArrowRightIcon
} from '@heroicons/react/24/outline';

const Home = () => {
  const { isAuthenticated } = useAuth();

  const features = [
    {
      icon: CalendarIcon,
      title: 'Eventos Únicos',
      description: 'Descubre y participa en eventos increíbles en tu área'
    },
    {
      icon: UserGroupIcon,
      title: 'Comunidad Activa',
      description: 'Conecta con personas que comparten tus intereses'
    },
    {
      icon: MapPinIcon,
      title: 'Ubicaciones Perfectas',
      description: 'Encuentra los mejores lugares para tus eventos'
    },
    {
      icon: TicketIcon,
      title: 'Gestión Simple',
      description: 'Organiza y gestiona eventos de manera fácil y eficiente'
    }
  ];

  return (
    <div className="space-y-16">
      {/* Hero Section */}
      <section className="text-center py-20 bg-gradient-to-br from-primary-50 to-primary-100 rounded-3xl">
        <div className="max-w-4xl mx-auto px-4">
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6">
            Conecta, Organiza y
            <span className="text-primary-600 block">Celebra Eventos</span>
          </h1>
          <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
            La plataforma definitiva para descubrir, crear y participar en eventos increíbles. 
            Únete a nuestra comunidad y haz que cada momento sea especial.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            {!isAuthenticated ? (
              <>
                <Link
                  to="/register"
                  className="btn-primary text-lg px-8 py-4 inline-flex items-center"
                >
                  Comenzar Ahora
                  <ArrowRightIcon className="ml-2 h-5 w-5" />
                </Link>
                <Link
                  to="/events"
                  className="btn-secondary text-lg px-8 py-4"
                >
                  Explorar Eventos
                </Link>
              </>
            ) : (
              <Link
                to="/dashboard"
                className="btn-primary text-lg px-8 py-4 inline-flex items-center"
              >
                Ir al Dashboard
                <ArrowRightIcon className="ml-2 h-5 w-5" />
              </Link>
            )}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section>
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-gray-900 mb-4">
            ¿Por qué elegir Plataforma Encuentro?
          </h2>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Nuestra plataforma te ofrece todo lo que necesitas para crear y participar en eventos memorables
          </p>
        </div>
        
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8">
          {features.map((feature, index) => (
            <div key={index} className="card text-center hover:shadow-lg transition-shadow duration-300">
              <div className="w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <feature.icon className="h-8 w-8 text-primary-600" />
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">
                {feature.title}
              </h3>
              <p className="text-gray-600">
                {feature.description}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Section */}
      <section className="bg-gradient-to-r from-primary-600 to-primary-700 rounded-3xl p-12 text-center text-white">
        <h2 className="text-3xl font-bold mb-4">
          ¿Listo para comenzar?
        </h2>
        <p className="text-xl mb-8 opacity-90">
          Únete a miles de usuarios que ya están creando eventos increíbles
        </p>
        {!isAuthenticated ? (
          <Link
            to="/register"
            className="bg-white text-primary-600 hover:bg-gray-100 font-semibold py-3 px-8 rounded-lg text-lg transition-colors duration-200 inline-flex items-center"
          >
            Crear Cuenta Gratis
            <ArrowRightIcon className="ml-2 h-5 w-5" />
          </Link>
        ) : (
          <Link
            to="/events"
            className="bg-white text-primary-600 hover:bg-gray-100 font-semibold py-3 px-8 rounded-lg text-lg transition-colors duration-200 inline-flex items-center"
          >
            Explorar Eventos
            <ArrowRightIcon className="ml-2 h-5 w-5" />
          </Link>
        )}
      </section>
    </div>
  );
};

export default Home;
