import {useState} from 'react';
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid, GridSpan} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {TextArea} from '@astryxdesign/core/TextArea';
import {AlertDialog} from '@astryxdesign/core/AlertDialog';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {List, ListItem} from '@astryxdesign/core/List';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime, tunisInputToIso} from '../../lib/dates';
import {openPdf} from '../../lib/pdf';
import {applicationStatus, atsLevel, interviewStatus, INTERVIEW_MODE, matchLevel} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreHero} from '../../components/ScoreGauge';
import {StatusBadge} from '../../components/StatusBadge';
import {Breakdown, SkillLists} from '../../components/MatchDetails';
import {emptyInterview, InterviewFields, type InterviewDraft} from '../../components/InterviewForm';
import {AiUnavailableBanner, ErrorBanner, Loading} from '../../components/States';

type Decision = 'preselectionnee' | 'acceptee' | 'refusee';
interface Detail {
  match?: {s_sem?: number; c_comp?: number; matching_skills?: string[]; missing_skills?: string[]};
  explication?: string | null;
}

export default function CandidateDetailPage() {
  const id = Number(useParams().id);
  const showToast = useToast();
  const app = useApi(() => call(api.GET('/entreprise/candidatures/{cand_id}', {params: {path: {cand_id: id}}})), [id]);
  const [comment, setComment] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<Decision | null>(null);
  const [draft, setDraft] = useState<InterviewDraft>(emptyInterview);

  const path = {params: {path: {cand_id: id}}};
  const decide = async (statut: Decision) => {
    setBusy(statut);
    try {
      await call(api.POST('/entreprise/candidatures/{cand_id}/statut', {...path, body: {statut, commentaire: comment.trim() || null}}));
      showToast({body: t.company.statusChanged(applicationStatus(statut).label)});
      setComment('');
      setConfirm(null);
      await app.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };

  const schedule = async () => {
    if (!draft.when) return;
    setBusy('schedule');
    try {
      await call(
        api.POST('/entreprise/candidatures/{cand_id}/entretiens', {
          ...path,
          body: {date_heure: tunisInputToIso(draft.when), mode: draft.mode, lieu: draft.place.trim() || null, commentaire: draft.note.trim() || null},
        }),
      );
      showToast({body: t.company.scheduled});
      setDraft(emptyInterview());
      await app.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };

  if (app.isLoading && !app.data) return <Loading />;
  if (app.error) return <ErrorBanner error={app.error} onRetry={() => void app.reload()} />;
  const a: Schemas['CandidatureEntrepriseOut'] = app.data!;
  const detail = (a.detail_matching ?? {}) as Detail;
  const match = {
    s_sem: detail.match?.s_sem,
    c_comp: detail.match?.c_comp,
    competences_communes: detail.match?.matching_skills,
    competences_manquantes: detail.match?.missing_skills,
  };
  const name = `${a.etudiant.prenom} ${a.etudiant.nom}`;
  const isFinal = ['acceptee', 'refusee', 'retiree'].includes(a.statut);
  const canSchedule = !['refusee', 'retiree'].includes(a.statut);

  return (
    <VStack gap={5}>
      <PageHeader
        title={name}
        description={`${a.etudiant.email} · ${t.company.applied(formatDateTime(a.date_depot))}`}
        actions={
          <>
            <StatusBadge status={applicationStatus(a.statut)} />
            <Button label={t.common.back} variant="ghost" onClick={() => history.back()} />
          </>
        }
      />
      <AiUnavailableBanner ia={a.ia} />
      <Grid columns={5} gap={6} align="start">
        <GridSpan columns={3}>
        <VStack gap={6}>
          <Card>
            <VStack gap={4}>
              <HStack gap={6} justify="between" vAlign="start">
                <VStack gap={1}>
                  <Heading level={2}>{t.company.breakdown}</Heading>
                  <Text type="supporting" color="secondary">
                    {t.score.formula}
                  </Text>
                </VStack>
                <HStack gap={8} vAlign="start">
                  <ScoreHero label={t.score.match} score={a.score_matching} level={matchLevel(a.score_matching)} size="md" />
                  <ScoreHero label={t.score.ats} score={a.score_ats} level={atsLevel(a.score_ats)} size="md" />
                </HStack>
              </HStack>
              <Breakdown match={match} />
              <SkillLists match={match} />
            </VStack>
          </Card>
          {detail.explication && (
            <Card>
              <VStack gap={3}>
                <Heading level={2}>{t.company.why}</Heading>
                <Card variant="muted">
                  <Text display="block">{detail.explication}</Text>
                </Card>
              </VStack>
            </Card>
          )}
          <Card>
            <VStack gap={3}>
              <HStack justify="between" vAlign="center">
                <Heading level={2}>{t.company.cvPdf}</Heading>
                <Button
                  label={t.company.openPdf}
                  onClick={() => openPdf(a.cv_pdf_url).catch(e => showToast({body: (e as Error).message, type: 'error'}))}
                />
              </HStack>
              <MetadataList label={{width: 140}}>
                <MetadataListItem label={t.company.university}>
                  <Text>{a.etudiant.universite || t.common.notProvided}</Text>
                </MetadataListItem>
                <MetadataListItem label={t.profile.level}>
                  <Text>{a.etudiant.niveau_etude || t.common.notProvided}</Text>
                </MetadataListItem>
              </MetadataList>
              {a.message && <Text>{`${t.company.message}: ${a.message}`}</Text>}
              {a.texte_cv?.trim() ? (
                <Collapsible trigger={<Text weight="medium">{t.company.cvText}</Text>} defaultIsOpen={false}>
                  <VStack gap={0.5}>
                    {a.texte_cv
                      .split('\n')
                      .filter(line => line.trim())
                      .map((line, i) => (
                        <Text key={i} display="block">
                          {line}
                        </Text>
                      ))}
                  </VStack>
                </Collapsible>
              ) : (
                <Text color="secondary">{t.cv.noText}</Text>
              )}
            </VStack>
          </Card>
        </VStack>
        </GridSpan>
        <GridSpan columns={2}>
        <VStack gap={6}>
          <Card>
            <VStack gap={3}>
              <Heading level={2}>{t.company.decision}</Heading>
              {!isFinal && (
                <>
                  <TextArea label={t.company.decisionComment} value={comment} onChange={setComment} rows={2} isOptional />
                  <HStack gap={2} wrap="wrap">
                    {a.statut === 'soumise' && (
                      <Button
                        label={t.company.preselect}
                        variant="primary"
                        isLoading={busy === 'preselectionnee'}
                        isDisabled={busy !== null}
                        onClick={() => void decide('preselectionnee')}
                      />
                    )}
                    <Button label={t.company.accept} isDisabled={busy !== null} onClick={() => setConfirm('acceptee')} />
                    <Button label={t.company.refuse} variant="destructive" isDisabled={busy !== null} onClick={() => setConfirm('refusee')} />
                  </HStack>
                </>
              )}
              {isFinal && <StatusBadge status={applicationStatus(a.statut)} />}
            </VStack>
          </Card>
          {canSchedule && (
            <Card>
              <VStack gap={3}>
                <VStack gap={1}>
                  <Heading level={2}>{t.company.schedule}</Heading>
                  <Text color="secondary">{t.company.scheduleText}</Text>
                </VStack>
                <InterviewFields value={draft} onChange={setDraft} />
                <HStack justify="end">
                  <Button
                    label={t.company.scheduleSubmit}
                    variant="primary"
                    isLoading={busy === 'schedule'}
                    isDisabled={!draft.when || busy !== null}
                    onClick={() => void schedule()}
                  />
                </HStack>
              </VStack>
            </Card>
          )}
          {a.entretiens.length > 0 && (
            <Card>
              <VStack gap={2}>
                <Heading level={2}>{t.company.interviewsTitle}</Heading>
                <List hasDividers>
                  {a.entretiens.map(e => (
                    <ListItem
                      key={e.id}
                      label={<Text weight="medium">{formatDateTime(e.date_heure)}</Text>}
                      description={<Text type="supporting">{[INTERVIEW_MODE[e.mode] ?? e.mode, e.lieu].filter(Boolean).join(' · ')}</Text>}
                      endContent={<StatusBadge status={interviewStatus(e.statut)} />}
                    />
                  ))}
                </List>
                <HStack>
                  <Button label={t.nav.interviews} variant="ghost" size="sm" href="/company/interviews" />
                </HStack>
              </VStack>
            </Card>
          )}
        </VStack>
        </GridSpan>
      </Grid>
      <AlertDialog
        isOpen={confirm !== null}
        onOpenChange={o => !o && setConfirm(null)}
        title={confirm === 'refusee' ? t.company.refuseTitle : t.company.acceptTitle}
        description={confirm === 'refusee' ? t.company.refuseText : t.company.acceptText}
        actionLabel={confirm === 'refusee' ? t.company.refuse : t.company.accept}
        actionVariant={confirm === 'refusee' ? 'destructive' : 'primary'}
        cancelLabel={t.common.cancel}
        isActionLoading={busy === confirm}
        onAction={() => confirm && void decide(confirm)}
      />
    </VStack>
  );
}
