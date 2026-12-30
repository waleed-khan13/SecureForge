import {useState} from 'react';
export function Demo({show}: any) {
 if (show) useState(false);
 console.debug('sample');
 return <img src="/example.png" alt="Demo"/>;
}
