/**
 * CU07 Gérer ses CV versionnés. The active CV comes first with its ATS report (AI extra): score, what the
 * parser sees, points lost and the improvement plan. Older versions follow (activate, open, delete).
 */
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
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {AI_EXTRAS} from '../../lib/env';
import {formatDateTime} from '../../lib/dates';
import {isPdf, openPdf} from '../../lib/pdf';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {SkillChip} from '../../components/SkillChip';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {AiUnavailableBanner, Loaded} from '../../components/States';
import {AtsScoreCard, AtsViewCard, LostPointsCard, PlanCard, atsLayout} from '../../components/AtsReport';

type Cv = Schemas['CVOut'];

function UploadDialog({isOpen, onClose, onDone}: {isOpen: boolean; onClose: () => void; onDone: () => void}) {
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
      onClose();
      onDone();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setIsUploading(false);
    }
  };
  const close = (o: boolean) => !o && !isUploading && onClose();
  return (
    <Dialog isOpen={isOpen} onOpenChange={close} width={520} purpose="form">
      <DialogHeader title={t.cv.import} onOpenChange={close} />
      <VStack gap={4} padding={4}>
        <FileInput label={t.cv.file} description={t.cv.importHint} value={file} onChange={f => setFile((Array.isArray(f) ? f[0] : f) ?? null)} accept="application/pdf,.pdf" maxSize={5 * 1024 * 1024} />
        <HStack gap={2} justify="end">
          <Button label={t.common.cancel} isDisabled={isUploading} onClick={onClose} />
          <Button label={t.cv.import} variant="primary" isLoading={isUploading} isDisabled={!file} onClick={() => void upload()} />
        </HStack>
      </VStack>
    </Dialog>
  );
}

/** One version: file, date, skills and its actions. */
function VersionCard({cv, onChanged}: {cv: Cv; onChanged: () => void}) {
  const {run, isPending} = useRun();
  const [isDeleting, setIsDeleting] = useState(false);
  const path = {params: {path: {cv_id: cv.id}}};
  return (
    <Card>
      <VStack gap={3}>
        <VStack gap={0.5}>
          <HStack gap={2} vAlign="center" wrap="wrap">
            <Heading level={3}>{t.cv.version(cv.version)}</Heading>
            {cv.est_actif && <Badge label={t.cv.active} variant="green" />}
          </HStack>
          <Text color="secondary">{`${cv.nom_fichier} · ${t.cv.imported(formatDateTime(cv.date_import))}`}</Text>
          <Text type="supporting" color="secondary">
            {t.cv.usedBy(cv.nb_candidatures ?? 0)}
          </Text>
        </VStack>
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

function subtitle(cv: Cv | undefined): string {
  if (!cv) return t.cv.text;
  const parts = [cv.nom_fichier];
  if (cv.analyse) parts.push(t.cv.analysedOn(formatDateTime(cv.analyse.date_analyse)));
  const layout = atsLayout(cv.analyse);
  if (layout) parts.push(layout);
  return parts.join(' · ');
}

export default function MesCvPage() {
  const cvs = useApi(() => call(api.GET('/etudiant/cvs')));
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const active = cvs.data?.find(c => c.est_actif);
  const a = AI_EXTRAS ? active?.analyse : null;
  return (
    <VStack gap={5}>
      <PageHeader
        title={t.cv.title}
        description={subtitle(active)}
        actions={
          <HStack gap={2} wrap="wrap">
            {active && <Button label={t.cv.download} onClick={() => void openPdf(active.pdf_url)} />}
            <Button label={t.cv.import} variant="primary" onClick={() => setIsUploadOpen(true)} />
          </HStack>
        }
      />
      <Loaded
        state={cvs}
        empty={{when: d => !d.length, title: t.cv.noneTitle, description: t.cv.noneText, actions: <Button label={t.cv.import} variant="primary" onClick={() => setIsUploadOpen(true)} />}}
      >
        {list => (
          <VStack gap={6}>
            {a && a.score_ats != null && (
              <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
                <VStack gap={4}>
                  <AtsScoreCard a={a} />
                  <AtsViewCard a={a} />
                </VStack>
                <VStack gap={4}>
                  <LostPointsCard a={a} />
                  <PlanCard a={a} />
                </VStack>
              </Grid>
            )}
            <VStack gap={3}>
              <Heading level={2}>{t.cv.versions}</Heading>
              <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
                {list.map(cv => (
                  <VersionCard key={cv.id} cv={cv} onChanged={() => void cvs.reload()} />
                ))}
              </Grid>
            </VStack>
          </VStack>
        )}
      </Loaded>
      <UploadDialog isOpen={isUploadOpen} onClose={() => setIsUploadOpen(false)} onDone={() => void cvs.reload()} />
    </VStack>
  );
}
