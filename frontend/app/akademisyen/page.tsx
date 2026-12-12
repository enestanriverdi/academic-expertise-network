import type { Metadata } from 'next';
import { ProfileView } from './profile-view';

export const metadata: Metadata = { title: 'Akademisyen profili' };

export default function AcademicPage() {
  return <ProfileView />;
}
