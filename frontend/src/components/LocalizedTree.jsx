import React from 'react';
import { translate } from '../i18n.js';

function localize(node, language) {
  if (typeof node === 'string') {
    const leading = node.match(/^\s*/)?.[0] || '';
    const trailing = node.match(/\s*$/)?.[0] || '';
    const value = node.trim();
    return value ? `${leading}${translate(value, language)}${trailing}` : node;
  }
  if (Array.isArray(node)) return node.map(child => localize(child, language));
  if (!React.isValidElement(node)) return node;

  const props = {};
  for (const [key, value] of Object.entries(node.props)) {
    if (key === 'children') continue;
    if (typeof value === 'string' && ['aria-label', 'title', 'placeholder', 'alt', 'label', 'hint', 'error', 'description', 'name'].includes(key)) {
      props[key] = translate(value, language);
    }
  }
  return React.cloneElement(node, props, localize(node.props.children, language));
}

export default function LocalizedTree({ language = 'en', children }) {
  return localize(children, language);
}
