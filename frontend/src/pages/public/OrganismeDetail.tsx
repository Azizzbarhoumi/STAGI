/** CU05: one verified organisme and its published offers. */
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Heading} from '@astryxdesign/core/Heading';
import {api, ApiError, call} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {OfferCard} from '../../components/OfferList';
import {ReportButton} from '../../components/ReportButton';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

export default function OrganismeDetailPage() {
  const id = Number(useParams().id);
  const {role} = useAuth();
  const org = useApi(() => call(api.GET('/organismes/{org_id}', {params: {path: {org_id: id}}})), [id]);
  const offres = useApi(() => call(api.GET('/offres', {params: {query: {organisme_id: id}}})), [id]);
  if (org.isLoading && !org.data) return <Loading />;
  if (org.error) {
    if (org.error instanceof ApiError && org.error.status === 404)
      return <EmptyState title={t.offers.orgNotFound} actions={<Button label={t.nav.organismes} href="/organismes" />} />;
    return <ErrorBanner error={org.error} onRetry={() => void org.reload()} />;
  }
  const o = org.data!;
  const detail = (oid: number) => (role === 'etudiant' ? `/etudiant/offres/${oid}` : `/offres/${oid}`);
  return (
    <VStack gap={5}>
      <PageHeader
        title={o.raison_sociale}
        description={[o.secteur, o.adresse].filter(Boolean).join(' · ')}
        actions={
          <>
            <ReportButton type="ORGANISME" id={o.id} what={o.raison_sociale} />
            <Button label={t.common.back} variant="ghost" href="/organismes" />
          </>
        }
      />
      {(o.description || o.site_web) && (
        <Card>
          <VStack gap={2}>
            {o.description && <Text display="block">{o.description}</Text>}
            {o.site_web && (
              <Link href={o.site_web} target="_blank">
                {o.site_web}
              </Link>
            )}
          </VStack>
        </Card>
      )}
      <Heading level={2}>{t.offers.orgOffers(o.nb_offres)}</Heading>
      {offres.data && (
        <Grid columns={{minWidth: 340, max: 2}} gap={4} align="stretch">
          {offres.data.map(of => (
            <OfferCard key={of.id} offre={of} href={detail(of.id)} />
          ))}
        </Grid>
      )}
    </VStack>
  );
}
