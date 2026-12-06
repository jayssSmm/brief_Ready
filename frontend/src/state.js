// idle -> loading -> success | error
export const initial = { phase: 'idle', data: null, error: null };

export function reducer(state, action) {
  switch (action.type) {
    case 'submit':  return { phase: 'loading', data: null, error: null };
    case 'success': return { phase: 'success', data: action.data, error: null };
    case 'error':   return { phase: 'error', data: null, error: action.error };
    case 'reset':   return initial;
    default:        return state;
  }
}
