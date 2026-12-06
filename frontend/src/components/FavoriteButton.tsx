/** CU10 Consulter ses offres favorites: add or remove an offer, from the list, the detail or the favourites page. */
import {Button} from '@astryxdesign/core/Button';
import {Icon} from '@astryxdesign/core/Icon';
import {BookmarkIcon} from '@heroicons/react/24/outline';
import {BookmarkIcon as BookmarkSolidIcon} from '@heroicons/react/24/solid';
import {api, call} from '../api/client';
import {useRun} from '../lib/useApi';
import {t} from '../lib/i18n';

export function FavoriteButton({
  offreId,
  isFavorite,
  isIconOnly = false,
  onChanged,
}: {
  offreId: number;
  isFavorite: boolean;
  isIconOnly?: boolean;
  onChanged?: () => void;
}) {
  const {run, pending} = useRun();
  const toggle = async () => {
    const path = {params: {path: {offre_id: offreId}}};
    const r = await run(
      'fav',
      (): Promise<unknown> =>
        isFavorite ? call(api.DELETE('/etudiant/favoris/{offre_id}', path)) : call(api.POST('/etudiant/favoris/{offre_id}', path)),
      isFavorite ? t.offers.favoriteRemoved : t.offers.favoriteAdded,
    );
    if (r !== undefined) onChanged?.();
  };
  return (
    <Button
      label={isFavorite ? t.offers.unfavorite : t.offers.favorite}
      isIconOnly={isIconOnly}
      variant={isIconOnly ? 'ghost' : 'secondary'}
      icon={<Icon icon={isFavorite ? BookmarkSolidIcon : BookmarkIcon} size="md" />}
      isLoading={pending === 'fav'}
      aria-pressed={isFavorite}
      onClick={() => void toggle()}
    />
  );
}
