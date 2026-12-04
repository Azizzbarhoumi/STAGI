import {fetchBlobUrl} from '../api/client';

/** Opens a protected PDF (sent with the token) in a new tab. */
export async function openPdf(path: string): Promise<void> {
  const tab = window.open('', '_blank');
  const url = await fetchBlobUrl(path);
  if (tab) tab.location.href = url;
  else window.location.href = url;
}

export function isPdf(file: File): boolean {
  return file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf');
}
