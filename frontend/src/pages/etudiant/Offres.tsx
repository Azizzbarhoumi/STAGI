/** CU09 Rechercher et filtrer les offres, with CU10 favourites. */
import {VStack} from '@astryxdesign/core/VStack';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {OfferList} from '../../components/OfferList';

export default function StudentOffersPage() {
  return (
    <VStack gap={5}>
      <PageHeader title={t.offers.searchTitle} description={t.offers.searchText} />
      <OfferList detailPath={id => `/etudiant/offres/${id}`} canFavorite />
    </VStack>
  );
}
