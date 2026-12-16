const saved=localStorage.getItem('medrestore-theme');
document.documentElement.dataset.theme=saved==='dark'?'dark':'light';
export function initTheme(){const button=document.querySelector('[data-theme-toggle]');if(!button)return;const label=()=>button.textContent=document.documentElement.dataset.theme==='dark'?'Light mode':'Dark mode';label();button.addEventListener('click',()=>{const next=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=next;localStorage.setItem('medrestore-theme',next);label()})}
