/** CU07 Gérer ses CV versionnés: import (new active version), activate, open, delete, re-run the analysis. */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {FileInput} from '@astryxdesign/core/FileInput';
import {Divider} from '@astryxdesign/core/Divider';
import {List, ListItem} from '@astryxdesign/core/List';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {AI_EXTRAS} from '../../lib/env';
import {formatDateTime} from '../../lib/dates';
import {niveauAts} from '../../lib/status';
import {isPdf, openPdf} from '../../lib/pdf';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {SkillChip} from '../../components/SkillChip';
import {ScoreHero} from '../../components/ScoreGauge';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {AiUnavailableBanner, Loaded} from '../../components/States';

type Cv = Schemas['CVOut'];
interface Lost {
  label: string;
  earned: number;
  max: number;
  fix?: string | null;
}
interface Plan {
  potential_label?: string;
  steps?: {action?: string; points_gain: number}[];
}

/** AI extras (FEATURE_AI_EXTRAS): ATS score, points lost and improvement plan. Outside the use cases. */
function AtsExtras({cv}: {cv: Cv}) {
  const a = cv.analyse;
  if (!a || a.score_ats == null) return null;
  const plan = (a.plan ?? {}) as Plan;
  return (
    <VStack gap={3}>
      <Divider label={t.cv.extrasTitle} />
      <ScoreHero label={t.cv.atsScore} score={a.score_ats} level={niveauAts(a.score_ats)} size="md" />
      <Text type="label" color="secondary">
        {t.cv.lostPoints}
      </Text>
      <List density="compact" hasDividers>
        {(a.points_perdus as unknown as Lost[]).slice(0, 5).map(p => (
          <ListItem key={p.label} label={`${p.label} : ${p.earned}/${p.max}`} description={p.fix ?? undefined} />
        ))}
      </List>
      {plan.steps?.length ? (
        <>
          <Text type="label" color="secondary">
            {t.cv.plan}
          </Text>
          <List density="compact" listStyle="decimal">
            {plan.steps.map((s, i) => (
              <ListItem key={i} label={`+${s.points_gain} · ${s.action ?? ''}`} />
            ))}
          </List>
        </>
      ) : null}
    </VStack>
  );
}

function CvCard({cv, onChanged}: {cv: Cv; onChanged: () => void}) {
  const {run, isPending} = useRun();
  const [isDeleting, setIsDeleting] = useState(false);
  const path = {params: {path: {cv_id: cv.id}}};
  return (
    <Card>
      <VStack gap={3}>
        <HStack gap={3} justify="between" vAlign="start" wrap="wrap">
          <VStack gap={0.5}>
            <HStack gap={2} vAlign="center" wrap="wrap">
              <Heading level={2}>{t.cv.version(cv.version)}</Heading>
              {cv.est_actif && <Badge label={t.cv.active} variant="green" />}
            </HStack>
            <Text color="secondary">{`${cv.nom_fichier} · ${t.cv.imported(formatDateTime(cv.date_import))}`}</Text>
            <Text type="supporting" color="secondary">
              {t.cv.usedBy(cv.nb_candidatures ?? 0)}
            </Text>
          </VStack>
        </HStack>
        <AiUnavailableBanner ia={cv.ia} />
        <VStack gap={2}>
          <Text type="label" color="secondary">
            {t.cv.skills}
          </Text>
          {cv.competences.length ? (
            <HStack gap={2} wrap="wrap">
              {cv.competences.map(s => (
                <SkillChip key={s} label={s} />
              ))}
            </HStack>
          ) : (
            <Text color="secondary">{t.cv.noSkills}</Text>
          )}
        </VStack>
        {AI_EXTRAS && <AtsExtras cv={cv} />}
        <HStack gap={2} justify="end" wrap="wrap">
          <Button label={t.cv.open} variant="ghost" onClick={() => void openPdf(cv.pdf_url)} />
          {!cv.ia.disponible && (
            <Button
              label={t.cv.analyse}
              variant="secondary"
              isLoading={isPending('analyse')}
              onClick={async () => {
                await run('analyse', () => call(api.POST('/etudiant/cvs/{cv_id}/analyser', path)), t.cv.analysed);
                onChanged();
              }}
            />
          )}
          {!(cv.nb_candidatures ?? 0) && <Button label={t.common.delete} variant="secondary" onClick={() => setIsDeleting(true)} />}
          {!cv.est_actif && (
            <Button
              label={t.cv.activate}
              variant="primary"
              isLoading={isPending('activate')}
              onClick={async () => {
                await run('activate', () => call(api.POST('/etudiant/cvs/{cv_id}/activer', path)), t.cv.activated);
                onChanged();
              }}
            />
          )}
        </HStack>
      </VStack>
      <ConfirmDialog
        isOpen={isDeleting}
        title={t.cv.deleteTitle}
        text={t.cv.deleteText}
        actionLabel={t.common.delete}
        isPending={isPending('delete')}
        onCancel={() => setIsDeleting(false)}
        onConfirm={async () => {
          await run('delete', () => call(api.DELETE('/etudiant/cvs/{cv_id}', path)), t.cv.deleted);
          setIsDeleting(false);
          onChanged();
        }}
      />
    </Card>
  );
}

export default function MesCvPage() {
  const cvs = useApi(() => call(api.GET('/etudiant/cvs')));
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const showToast = useToast();
  const upload = async () => {
    if (!file) return;
    if (!isPdf(file)) return showToast({body: t.cv.notPdf, type: 'error'});
    setIsUploading(true);
    try {
      const form = new FormData();
      form.append('file', file);
      const cv = await call(
        api.POST('/etudiant/cvs', {body: form as unknown as {file: string}, bodySerializer: b => b as unknown as FormData}), // multipart, sent as is
      );
      showToast({body: cv.ia.disponible ? t.cv.uploaded : t.cv.uploadedNoAi});
      setFile(null);
      await cvs.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setIsUploading(false);
    }
  };
  return (
    <VStack gap={5}>
      <PageHeader title={t.cv.title} description={t.cv.text} />
      <Card>
        <VStack gap={3}>
          <Heading level={2}>{t.cv.import}</Heading>
          <FileInput label={t.cv.file} description={t.cv.importHint} value={file} onChange={f => setFile((Array.isArray(f) ? f[0] : f) ?? null)} accept="application/pdf,.pdf" maxSize={5 * 1024 * 1024} />
          <HStack justify="end">
            <Button label={t.cv.import} variant="primary" isLoading={isUploading} isDisabled={!file} onClick={() => void upload()} />
          </HStack>
        </VStack>
      </Card>
      <Loaded state={cvs} empty={{when: d => !d.length, title: t.cv.noneTitle, description: t.cv.noneText}}>
        {list => (
          <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
            {list.map(cv => (
              <CvCard key={cv.id} cv={cv} onChanged={() => void cvs.reload()} />
            ))}
          </Grid>
        )}
      </Loaded>
    </VStack>
  );
}
