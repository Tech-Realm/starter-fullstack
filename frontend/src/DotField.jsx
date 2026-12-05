import { useEffect, useRef } from 'react';
import { mountDotField } from './dotfield.js';

// The hero's one moving asset: a dot-matrix field with slow wave lines (see dotfield.js for the rules).
export default function DotField() {
  const ref = useRef(null);
  useEffect(() => mountDotField(ref.current), []);
  return <canvas ref={ref} className="field" aria-hidden="true" />;
}
