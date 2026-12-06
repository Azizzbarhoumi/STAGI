/**
 * CU23 an application (CV, score, explanation, letter); the decisions CU49 Présélectionner, CU50 Refuser, CU52 Accepter
 * (after a finished interview) and the PFE subject sent after the acceptance; CU24 propose slots; CU26 messages.
 */
import {useState} from 'react';
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {TextArea} from '@astryxdesign/core/TextArea';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {candidatureStatut, niveauMatching} from '../../lib/status';
import {openPdf} from '../../lib/pdf';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreHero} from '../../components/ScoreGauge';
import {Breakdown, SkillLists} from '../../components/MatchDetails';
import {ClampedText} from '../../components/ClampedText';
import {History} from '../../components/History';
import {Messages} from '../../components/Messages';
import {InterviewCard} from '../../components/InterviewCard';
import {ProposalCard} from '../../components/ProposalCard';
import {DecisionButtons} from '../../components/DecisionButtons';
import {ReportButton} from '../../components/ReportButton';
import {emptyInterview, interviewBody, InterviewFields} from '../../components/InterviewForm';
import {AiUnavailableBanner, Loaded} from '../../components/States';

interface Match {
  s_sem?: number;
  c_comp?: number;
  matching_skills?: string[];
  missing_skills?: string[];
}

export default function OrgCandidatureDetailPage() {
  const id = Number(useParams().id);
  const path = {params: {path: {cand_id: id}}};
  const cand = useApi(() => call(api.GET('/organisme/candidatures/{cand_id}', path)), [id]);
  const {run, isPending} = useRun();
  const showToast = useToast();
  const [draft, setDraft] = useState(emptyInterview());
  const [sujet, setSujet] = useState('');
  const reload = () => void cand.reload();

  return (
    <Loaded state={cand}>
      {c => {
        const dm = (c.detail_matching ?? {}) as {match?: Match; explication?: string | null};
        const m = dm.match ?? {};
        const name = `${c.etudiant.prenom} ${c.etudiant.nom}`;
        return (
          <VStack gap={5}>
            <PageHeader
              title={t.org.applicationTitle(name)}
              description={`${c.offre_titre} · ${[c.etudiant.etablissement, c.etudiant.niveau, c.etudiant.filiere].filter(Boolean).join(' · ')}`}
              actions={
                <>
                  <ReportButton type="UTILISATEUR" id={c.etudiant.id} what={name} />
                  <Button label={t.common.back} variant="ghost" href={`/organisme/offres/${c.offre_id}/candidatures`} />
                </>
              }
            />
            <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
              <VStack gap={4}>
                <Card>
                  <VStack gap={4}>
                    <HStack gap={4} justify="between" vAlign="start" wrap="wrap">
                      <VStack gap={2}>
                        <StatusBadge status={candidatureStatut(c.statut)} />
                        <Text color="secondary">{c.etudiant.email}</Text>
                        <Button label={t.org.cv} variant="secondary" onClick={() => void openPdf(c.cv_pdf_url)} />
                      </VStack>
                      <ScoreHero label={t.score.match} score={c.score_matching} level={niveauMatching(c.score_matching)} size="md" />
                    </HStack>
                    <AiUnavailableBanner ia={c.ia} />
                    <Breakdown match={m} />
                    <SkillLists match={{competences_communes: m.matching_skills, competences_manquantes: m.missing_skills}} />
                    {dm.explication && (
                      <VStack gap={1}>
                        <Text type="label" color="secondary">
                          {t.org.explanation}
                        </Text>
                        <Card variant="muted">
                          <ClampedText text={dm.explication} lines={3} />
                        </Card>
                      </VStack>
                    )}
                    <VStack gap={1}>
                      <Text type="label" color="secondary">
                        {t.applications.letter}
                      </Text>
                      <Text display="block" color={c.lettre_motivation ? undefined : 'secondary'}>
                        {c.lettre_motivation || t.applications.noLetter}
                      </Text>
                    </VStack>
                    {c.actions_possibles.some(a => ['preselectionner', 'accepter', 'refuser'].includes(a)) && (
                      <VStack gap={2}>
                        <Text type="label" color="secondary">
                          {t.org.decision}
                        </Text>
                        <DecisionButtons id={c.id} actions={c.actions_possibles} blocked={c.acceptation_bloquee} size="md" onDone={reload} />
                        {c.acceptation_bloquee && (
                          <Text type="supporting" color="secondary">
                            {c.acceptation_bloquee}
                          </Text>
                        )}
                      </VStack>
                    )}
                  </VStack>
                </Card>
                {c.actions_possibles.includes('planifierEntretien') && (
                  <Card>
                    <VStack gap={3}>
                      <Heading level={2}>{t.interviews.plan}</Heading>
                      <InterviewFields value={draft} onChange={setDraft} />
                      <HStack justify="end">
                        <Button
                          label={t.interviews.plan}
                          variant="primary"
                          isLoading={isPending('plan')}
                          onClick={async () => {
                            const {body, error} = interviewBody(draft);
                            if (!body) return showToast({body: error ?? '', type: 'error'});
                            const r = await run('plan', () => call(api.POST('/organisme/candidatures/{cand_id}/entretiens', {...path, body})), t.interviews.planned);
                            if (r) {
                              setDraft(emptyInterview());
                              reload();
                            }
                          }}
                        />
                      </HStack>
                    </VStack>
                  </Card>
                )}
                {c.entretiens.map(e => (
                  <InterviewCard
                    key={e.id}
                    e={e}
                    title={<Text color="secondary">{t.nav.interviews}</Text>}
                    isOrganisme
                    actions={
                      <>
                        {e.actions_possibles?.includes('annuler') && (
                          <Button
                            label={t.interviews.cancel}
                            variant="secondary"
                            isLoading={isPending(`a${e.id}`)}
                            onClick={async () => {
                              await run(`a${e.id}`, () => call(api.POST('/organisme/entretiens/{ent_id}/annuler', {params: {path: {ent_id: e.id}}})), t.interviews.cancelled);
                              reload();
                            }}
                          />
                        )}
                        {e.actions_possibles?.includes('terminer') && (
                          <Button
                            label={t.interviews.finish}
                            isLoading={isPending(`f${e.id}`)}
                            onClick={async () => {
                              await run(`f${e.id}`, () => call(api.POST('/organisme/entretiens/{ent_id}/terminer', {params: {path: {ent_id: e.id}}})), t.interviews.finished);
                              reload();
                            }}
                          />
                        )}
                      </>
                    }
                  />
                ))}
                {c.proposition && <ProposalCard p={c.proposition} />}
                {c.actions_possibles.includes('envoyerProposition') && (
                  <Card>
                    <VStack gap={3}>
                      <Heading level={2}>{t.proposals.send}</Heading>
                      <TextArea label={t.proposals.subject} description={t.proposals.sendHint} value={sujet} onChange={setSujet} rows={4} />
                      <HStack justify="end">
                        <Button
                          label={t.common.send}
                          variant="primary"
                          isDisabled={!sujet.trim()}
                          isLoading={isPending('prop')}
                          onClick={async () => {
                            const r = await run('prop', () => call(api.POST('/organisme/candidatures/{cand_id}/proposition', {...path, body: {sujet: sujet.trim()}})), t.proposals.sent);
                            if (r) {
                              setSujet('');
                              reload();
                            }
                          }}
                        />
                      </HStack>
                    </VStack>
                  </Card>
                )}
                <Card>
                  <VStack gap={2}>
                    <Heading level={2}>{t.applications.history}</Heading>
                    <History rows={c.historique} />
                  </VStack>
                </Card>
              </VStack>
              <Messages candidatureId={c.id} isClosed={c.statut === 'RETIREE'} />
            </Grid>
          </VStack>
        );
      }}
    </Loaded>
  );
}
