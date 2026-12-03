import React from 'react';

interface State { error: Error | null }

export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  state: State = { error: null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  componentDidCatch(error: Error) {
    console.error(error);
  }
  render() {
    if (this.state.error) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-paper p-6">
          <div className="max-w-md rounded-2xl border border-line bg-white p-8 text-center">
            <h1 className="text-xl font-bold">Something went wrong</h1>
            <p className="mt-2 text-sm text-ink-soft">The page hit an unexpected error. Reloading usually fixes it.</p>
            <button onClick={() => window.location.reload()} className="mt-6 h-11 rounded-xl bg-leaf-700 px-5 text-sm font-semibold text-white">Reload page</button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
