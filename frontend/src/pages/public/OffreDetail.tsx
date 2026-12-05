/** CU05: the public detail of an offer; applying needs a student account (CU02 then CU13). */
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {HStack} from '@astryxdesign/core/HStack';
import {api, ApiError, call} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {OfferFacts} from '../../components/OfferFacts';
import {ReportButton} from '../../components/ReportButton';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

export default function PublicOfferDetailPage() {
  const id = Number(useParams().id);
  const {role} = useAuth();
  const offre = useApi(() => call(api.GET('/offres/{offre_id}', {params: {path: {offre_id: id}}})), [id]);
  if (offre.isLoading && !offre.data) return <Loading />;
  if (offre.error) {
    if (offre.error instanceof ApiError && offre.error.status === 404)
      return <EmptyState title={t.offers.notFound} actions={<Button label={t.nav.offers} href="/offres" />} />;
    return <ErrorBanner error={offre.error} onRetry={() => void offre.reload()} />;
  }
  const o = offre.data!;
  return (
    <VStack gap={5}>
      <PageHeader
        title={o.titre}
        description={t.offers.meta(o.organisme.raison_sociale, o.ville, o.duree ? t.common.months(o.duree) : null)}
        actions={
          <>
            <ReportButton type="OFFRE" id={o.id} what={o.titre} />
            <Button label={t.common.back} variant="ghost" href="/offres" />
          </>
        }
      />
      <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
        <OfferFacts offre={o} organismeHref={`/organismes/${o.organisme.id}`} />
        <Card>
          <VStack gap={3}>
            <Text>{t.offers.loginToApply}</Text>
            <HStack gap={2} wrap="wrap">
              {role === 'etudiant' ? (
                <Button label={t.apply.title} variant="primary" href={`/etudiant/offres/${o.id}`} />
              ) : (
                <>
                  <Button label={t.nav.login} variant="primary" href="/connexion" />
                  <Button label={t.nav.signup} href="/inscription" />
                </>
              )}
            </HStack>
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}
