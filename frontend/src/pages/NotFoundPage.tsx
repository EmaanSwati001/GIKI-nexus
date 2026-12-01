import React from 'react';
import { Link } from 'react-router-dom';

export const NotFoundPage: React.FC = () => (
  <div className="max-w-lg py-16">
    <p className="eyebrow">404</p>
    <h1 className="page-title mt-2">This page doesn’t exist</h1>
    <p className="mt-3 text-slate-600">The link may be out of date, or the item was removed from the catalog.</p>
    <div className="mt-6 flex gap-3">
      <Link to="/" className="btn-primary">Go home</Link>
      <Link to="/search" className="btn-secondary">Search</Link>
    </div>
  </div>
);

export default NotFoundPage;
