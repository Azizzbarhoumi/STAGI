import {useState} from 'react';
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {TextArea} from '@astryxdesign/core/TextArea';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {useToast} from '@astryxdesign/core/Toast';
import {api, ApiError, call} from '../../api/client';
import {useNotifications} from '../../auth/NotificationsContext';
import {useApi} from '../../lib/useApi';
import {formatDate, formatDateTime} from '../../lib/dates';
import {scoreLevel} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreGauge} from '../../components/ScoreGauge';
import {SkillChip} from '../../components/SkillChip';
import {Advice, Breakdown, SkillLists} from '../../components/MatchDetails';
import {AiUnavailableBanner, EmptyState, ErrorBanner, Loading} from '../../components/States';

export default function OfferDetailPage() {
  const id = Number(useParams().id);
  const showToast = useToast();
  const bell = useNotifications();
  const [message, setMessage] = useState('');
  const [isApplying, setIsApplying] = useState(false);
  const offer = useApi(() => call(api.GET('/etudiant/offres/{offre_id}', {params: {path: {offre_id: id}}})), [id]);

  const apply = async () => {
    setIsApplying(true);
    try {
      await call(api.POST('/etudiant/candidatures', {body: {offre_id: id, message: message.trim() || null}}));
      showToast({body: t.offers.appliedToast});
      setMessage('');
      await Promise.all([offer.reload(), bell.refresh()]);
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setIsApplying(false);
    }
  };

  if (offer.isLoading && !offer.data) return <Loading />;
  if (offer.error) {
    if (offer.error instanceof ApiError && offer.error.status === 404)
      return <EmptyState title={t.offers.notFound} actions={<Button label={t.nav.allOffers} href="/student/offers" />} />;
    return <ErrorBanner error={offer.error} onRetry={() => void offer.reload()} />;
  }
  const data = offer.data!;
  const o = data.offre;

  return (
    <VStack gap={5}>
      <PageHeader
        title={o.titre}
        description={t.offers.meta(o.entreprise.nom, o.ville, t.common.months(o.duree))}
        actions={<Button label={t.common.back} variant="ghost" href="/student/recommendations" />}
      />
      <Grid columns={2} gap={4} align="start">
        <VStack gap={4}>
          <Card>
            <VStack gap={3}>
              <Heading level={2}>{t.offers.description}</Heading>
              <Text>{o.description}</Text>
              <MetadataList label={{width: 140}}>
                <MetadataListItem label={t.offers.company}>
                  <Text>{o.entreprise.ville ? `${o.entreprise.nom}, ${o.entreprise.ville}` : o.entreprise.nom}</Text>
                </MetadataListItem>
                <MetadataListItem label={t.offers.city}>
                  <Text>{o.ville}</Text>
                </MetadataListItem>
                <MetadataListItem label={t.offers.duration}>
                  <Text>{t.common.months(o.duree)}</Text>
                </MetadataListItem>
                {o.date_limite && (
                  <MetadataListItem label={t.company.columns.deadline}>
                    <Text>{formatDate(o.date_limite)}</Text>
                  </MetadataListItem>
                )}
                {o.date_publication && (
                  <MetadataListItem label={t.offers.publishedLabel}>
                    <Text>{formatDateTime(o.date_publication)}</Text>
                  </MetadataListItem>
                )}
              </MetadataList>
              <VStack gap={2}>
                <Text type="label" color="secondary">
                  {t.offers.requiredSkills}
                </Text>
                <HStack gap={2} wrap="wrap">
                  {o.competences.map(s => (
                    <SkillChip
                      key={s}
                      label={s}
                      kind={
                        data.competences_communes?.includes(s)
                          ? 'matched'
                          : data.competences_manquantes?.includes(s)
                            ? 'missing'
                            : 'neutral'
                      }
                    />
                  ))}
                </HStack>
              </VStack>
            </VStack>
          </Card>
        </VStack>
        <VStack gap={4}>
          <AiUnavailableBanner ia={data.ia} />
          {data.score != null && (
            <Card>
              <VStack gap={3}>
                <ScoreGauge label={t.score.match} score={data.score} size="lg" caption={t.score.matchLevel(scoreLevel(data.score).label)} />
                <Breakdown match={data} />
                <SkillLists match={data} />
                <Advice text={data.conseil} />
                <Text type="supporting" color="secondary">
                  {t.score.formula}
                </Text>
              </VStack>
            </Card>
          )}
          <Card>
            {data.deja_postule ? (
              <Banner
                status="success"
                title={t.offers.alreadyApplied}
                endContent={<Button label={t.offers.seeApplication} size="sm" href="/student/applications" />}
              />
            ) : (
              <VStack gap={3}>
                <TextArea
                  label={t.offers.message}
                  description={t.offers.messageHint}
                  value={message}
                  onChange={setMessage}
                  isOptional
                  rows={3}
                  maxLength={1000}
                />
                <HStack justify="end">
                  <Button
                    label={isApplying ? t.offers.applying : t.offers.apply}
                    variant="primary"
                    size="lg"
                    isLoading={isApplying}
                    onClick={() => void apply()}
                  />
                </HStack>
              </VStack>
            )}
          </Card>
        </VStack>
      </Grid>
    </VStack>
  );
}
