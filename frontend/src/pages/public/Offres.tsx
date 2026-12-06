/** CU05 Consulter les offres et organismes publics (Visiteur), with the CU38 filters. */
import {VStack} from '@astryxdesign/core/VStack';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {OfferList} from '../../components/OfferList';

export default function PublicOffersPage() {
  return (
    <VStack gap={5}>
      <PageHeader title={t.offers.publicTitle} description={t.offers.publicText} />
      <OfferList detailPath={id => `/offres/${id}`} />
    </VStack>
  );
}
