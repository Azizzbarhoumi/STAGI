/** Prototype screen 2. CU37 Consulter une offre and CU13 Déposer une candidature: offer detail, CV choice, cover letter, "Postuler" (CU33 checks shown). */
import {useEffect, useState} from 'react';
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {Selector} from '@astryxdesign/core/Selector';
import {TextArea} from '@astryxdesign/core/TextArea';
import {List, ListItem} from '@astryxdesign/core/List';
import {api, ApiError, call} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {niveauMatching} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreHero} from '../../components/ScoreGauge';
import {Breakdown, SkillLists} from '../../components/MatchDetails';
import {OfferFacts} from '../../components/OfferFacts';
import {FavoriteButton} from '../../components/FavoriteButton';
import {ReportButton} from '../../components/ReportButton';
import {WhyButton} from '../../components/WhyButton';
import {AiUnavailableBanner, EmptyState, ErrorBanner, Loading} from '../../components/States';

export default function StudentOfferDetailPage() {
  const id = Number(useParams().id);
  const offre = useApi(() => call(api.GET('/etudiant/offres/{offre_id}', {params: {path: {offre_id: id}}})), [id]);
  const cvs = useApi(() => call(api.GET('/etudiant/cvs')));
  const invitations = useApi(() => call(api.GET('/etudiant/invitations')));
  const [cvId, setCvId] = useState('');
  const [lettre, setLettre] = useState('');
  const {run, isPending} = useRun();

  useEffect(() => {
    const active = cvs.data?.find(c => c.est_actif) ?? cvs.data?.[0];
    if (active && !cvId) setCvId(String(active.id));
  }, [cvs.data, cvId]);

  if (offre.isLoading && !offre.data) return <Loading />;
  if (offre.error) {
    if (offre.error instanceof ApiError && offre.error.status === 404)
      return <EmptyState title={t.offers.notFound} actions={<Button label={t.nav.searchOffers} href="/etudiant/offres" />} />;
    return <ErrorBanner error={offre.error} onRetry={() => void offre.reload()} />;
  }
  const data = offre.data!;
  const o = data.offre;
  // CU51/CU41: an organisme invited me to this offer; applying answers the invitation
  const invitation = invitations.data?.find(i => i.offre.id === o.id && i.statut === 'ENVOYEE');
  // the "aucun CV" check is solved by the CV selector below: show the other failed checks
  const blocking = (data.recevabilite as {code: string; message: string}[]).filter(e => e.code !== 'aucun_cv' && e.code !== 'deja_postule');

  const apply = async () => {
    const r = await run(
      'apply',
      () => call(api.POST('/etudiant/candidatures', {body: {offre_id: id, cv_id: cvId ? Number(cvId) : null, lettre_motivation: lettre.trim() || null}})),
      t.apply.done,
    );
    if (r) {
      setLettre('');
      await offre.reload();
    }
  };

  return (
    <VStack gap={5}>
      <PageHeader
        title={o.titre}
        description={t.offers.meta(o.organisme.raison_sociale, o.ville, o.duree ? t.common.months(o.duree) : null)}
        actions={
          <>
            <FavoriteButton offreId={o.id} isFavorite={!!o.est_favori} onChanged={() => void offre.reload()} />
            <ReportButton type="OFFRE" id={o.id} what={o.titre} />
            <Button label={t.common.back} variant="ghost" href="/etudiant/recommandations" />
          </>
        }
      />
      <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
        <OfferFacts offre={o} organismeHref={`/organismes/${o.organisme.id}`} />
        <VStack gap={4}>
          <AiUnavailableBanner ia={data.ia} />
          {invitation && !data.candidature_id && <Banner status="info" title={t.invitations.banner(o.organisme.raison_sociale)} description={invitation.message || undefined} container="card" />}
          <Card>
            <VStack gap={4}>
              <Heading level={2}>{t.apply.title}</Heading>
              {data.candidature_id ? (
                <Banner
                  status="success"
                  title={t.apply.already}
                  container="card"
                  endContent={<Button label={t.apply.seeApplication} size="sm" href={`/etudiant/candidatures/${data.candidature_id}`} />}
                />
              ) : blocking.length ? (
                <VStack gap={2}>
                  <Banner status="warning" title={t.apply.notAdmissible} container="card" />
                  <List density="compact">
                    {blocking.map(e => (
                      <ListItem key={e.code} label={e.message} />
                    ))}
                  </List>
                </VStack>
              ) : !cvs.data?.length ? (
                <Banner
                  status="info"
                  title={(data.recevabilite as {code: string; message: string}[]).find(e => e.code === 'aucun_cv')?.message ?? t.apply.importCv}
                  container="card"
                  endContent={<Button label={t.apply.importCv} size="sm" href="/etudiant/cv" />}
                />
              ) : (
                <>
                  <Selector
                    label={t.apply.cv}
                    value={cvId}
                    onChange={v => setCvId(v ?? '')}
                    options={cvs.data.map(c => ({value: String(c.id), label: t.apply.cvOption(c.nom_fichier, c.version, c.est_actif)}))}
                  />
                  <TextArea
                    label={t.apply.letter}
                    description={t.apply.letterHint}
                    value={lettre}
                    onChange={setLettre}
                    rows={5}
                    maxLength={5000}
                    isOptional
                  />
                  <HStack justify="end">
                    <Button label={t.apply.submit} variant="primary" size="lg" isLoading={isPending('apply')} onClick={() => void apply()} />
                  </HStack>
                </>
              )}
            </VStack>
          </Card>
          {data.score != null && (
            <Card>
              <VStack gap={4}>
                <ScoreHero label={t.score.match} score={data.score} level={niveauMatching(data.score)} />
                <Breakdown match={data} />
                <SkillLists match={data} />
                <WhyButton text={data.conseil ?? null} />
                <Text type="supporting" color="secondary">
                  {t.reco.formula}
                </Text>
              </VStack>
            </Card>
          )}
        </VStack>
      </Grid>
    </VStack>
  );
}
