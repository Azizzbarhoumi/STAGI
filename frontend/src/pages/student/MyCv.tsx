import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Banner} from '@astryxdesign/core/Banner';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {FileInput} from '@astryxdesign/core/FileInput';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {List, ListItem} from '@astryxdesign/core/List';
import {Divider} from '@astryxdesign/core/Divider';
import {Icon} from '@astryxdesign/core/Icon';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {isPdf, openPdf} from '../../lib/pdf';
import {scoreLevel} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreGauge} from '../../components/ScoreGauge';
import {SkillChip} from '../../components/SkillChip';
import {AiUnavailableBanner, EmptyState, ErrorBanner, Loading} from '../../components/States';

type Cv = Schemas['CVOut'];

interface Check {
  id: string;
  block: string;
  label: string;
  earned: number;
  max: number;
  evidence?: string | null;
  fix?: string | null;
  how_checked?: string;
}
interface Block {
  max: number;
  earned: number;
}
interface PlanStep {
  item_id: string;
  block: string;
  label: string;
  action: string;
  effort: string;
  points_gain: number;
  example?: {original: string; suggested: string} | null;
}
interface Plan {
  steps?: PlanStep[];
  potential_label?: string;
  potential_gain?: number;
  disclaimer?: string;
}
interface AtsView {
  name?: string | null;
  email?: string | null;
  phone?: string | null;
  pages?: number;
  columns?: number;
  sections_found?: string[];
  education_entries?: string[];
  experience_count?: number;
  project_count?: number;
  skills?: string[];
}

const BLOCK_ORDER = ['parsing', 'content', 'skills'];
const fmt = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(1));
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** Upload dialog: PDF only (checked here and by the backend). */
function UploadDialog({
  isOpen,
  isReplacing,
  onOpenChange,
  onUploaded,
}: {
  isOpen: boolean;
  isReplacing: boolean;
  onOpenChange: (o: boolean) => void;
  onUploaded: () => void;
}) {
  const showToast = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState('');
  const [isUploading, setIsUploading] = useState(false);

  const upload = async () => {
    if (!file) return;
    if (!isPdf(file)) {
      setError(t.cv.notPdf);
      return;
    }
    setIsUploading(true);
    setError('');
    try {
      const body = new FormData();
      body.append('file', file);
      await call(
        api.POST('/etudiant/cv', {
          // multipart body: sent as is
          body: body as unknown as {file: string},
          bodySerializer: b => b as unknown as FormData,
        }),
      );
      showToast({body: t.cv.uploaded});
      setFile(null);
      onOpenChange(false);
      onUploaded();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <Dialog isOpen={isOpen} onOpenChange={o => !isUploading && onOpenChange(o)} width={520} purpose="form">
      <DialogHeader title={isReplacing ? t.cv.uploadNew : t.cv.uploadFirst} subtitle={t.cv.uploadHint} onOpenChange={o => !isUploading && onOpenChange(o)} />
      <VStack gap={4} padding={4}>
        {error && <Banner status="error" title={error} />}
        <FileInput
          label={t.cv.uploadLabel}
          value={file}
          accept=".pdf,application/pdf"
          mode="dropzone"
          onChange={f => {
            const picked = Array.isArray(f) ? f[0] ?? null : f;
            setFile(picked);
            setError(picked && !isPdf(picked) ? t.cv.notPdf : '');
          }}
          status={file && !isPdf(file) ? {type: 'error', message: t.cv.notPdf} : undefined}
        />
        <HStack gap={2} justify="end">
          <Button label={t.common.cancel} isDisabled={isUploading} onClick={() => onOpenChange(false)} />
          <Button
            label={isUploading ? t.cv.uploading : t.cv.upload}
            variant="primary"
            isLoading={isUploading}
            isDisabled={!file || !isPdf(file)}
            onClick={() => void upload()}
          />
        </HStack>
      </VStack>
    </Dialog>
  );
}

function AtsSees({view}: {view: AtsView}) {
  const sections = view.sections_found ?? [];
  const edu = view.education_entries?.length ?? 0;
  return (
    <Card>
      <VStack gap={3}>
        <VStack gap={1}>
          <Heading level={2}>{t.cv.atsSees}</Heading>
          <Text color="secondary">{t.cv.atsSeesText}</Text>
        </VStack>
        <MetadataList label={{width: 120}}>
          <MetadataListItem label={t.cv.seen.name}>
            <Text>{view.name || t.cv.notFound}</Text>
          </MetadataListItem>
          <MetadataListItem label={t.cv.seen.email}>
            <Text>{view.email ? `${t.cv.found}: ${view.email}` : t.cv.notFound}</Text>
          </MetadataListItem>
          <MetadataListItem label={t.cv.seen.phone}>
            <Text>{view.phone ? `${t.cv.found}: ${view.phone}` : t.cv.notFound}</Text>
          </MetadataListItem>
          <MetadataListItem label={t.cv.seen.sections}>
            <Text>{t.cv.sectionsFound(sections.length, sections.map(cap).join(', '))}</Text>
          </MetadataListItem>
          <MetadataListItem label={t.cv.seen.entries}>
            <Text>{t.cv.entries(edu, view.experience_count ?? 0, view.project_count ?? 0)}</Text>
          </MetadataListItem>
          <MetadataListItem label={t.cv.seen.columns}>
            <Text>{String(view.columns ?? '–')}</Text>
          </MetadataListItem>
          <MetadataListItem label={t.cv.seen.pages}>
            <Text>{String(view.pages ?? '–')}</Text>
          </MetadataListItem>
        </MetadataList>
      </VStack>
    </Card>
  );
}

function Checks({lost, all}: {lost: Check[]; all: Check[]}) {
  const [showAll, setShowAll] = useState(false);
  const rows = showAll ? all : lost;
  return (
    <Card>
      <VStack gap={3}>
        <HStack justify="between" vAlign="center">
          <Heading level={2}>{showAll ? t.cv.allChecks : t.cv.pointsLost}</Heading>
          {all.length > 0 && (
            <Button
              label={showAll ? t.cv.showLess : t.cv.showAll(all.length)}
              variant="ghost"
              size="sm"
              onClick={() => setShowAll(s => !s)}
            />
          )}
        </HStack>
        {rows.length === 0 ? (
          <Text color="secondary">{t.cv.noPointsLost}</Text>
        ) : (
          <List hasDividers>
            {rows.map(c => {
              const lostPts = c.max - c.earned;
              return (
                <ListItem
                  key={c.id}
                  align="start"
                  label={<Text weight="medium">{c.label}</Text>}
                  description={
                    <VStack gap={1}>
                      {c.evidence && (
                        <Text type="supporting" color="secondary">
                          {`${t.cv.evidence}: ${c.evidence}`}
                        </Text>
                      )}
                      {c.fix && <Text type="supporting">{`${t.cv.fix}: ${c.fix}`}</Text>}
                      {c.how_checked && (
                        <Text type="supporting" color="secondary">
                          {t.cv.checkedBy[c.how_checked] ?? c.how_checked}
                        </Text>
                      )}
                    </VStack>
                  }
                  startContent={
                    <Badge
                      label={lostPts > 0 ? `−${fmt(lostPts)}` : `${fmt(c.earned)}/${fmt(c.max)}`}
                      variant={lostPts <= 0 ? 'success' : c.earned === 0 ? 'error' : 'warning'}
                    />
                  }
                  endContent={<Badge label={t.cv.blocks[c.block] ?? c.block} />}
                />
              );
            })}
          </List>
        )}
      </VStack>
    </Card>
  );
}

function PlanCard({plan}: {plan: Plan}) {
  const steps = plan.steps ?? [];
  if (!steps.length) return null;
  const withExample = steps.find(s => s.example);
  return (
    <Card>
      <VStack gap={3}>
        <HStack justify="between" vAlign="center">
          <Heading level={2}>{t.cv.plan}</Heading>
          {plan.potential_gain != null && <Badge label={t.cv.planGain(plan.potential_gain)} variant="success" />}
        </HStack>
        <Text color="secondary">{t.cv.planText}</Text>
        <List hasDividers listStyle="decimal">
          {steps.map(s => (
            <ListItem
              key={s.item_id}
              align="start"
              label={<Text weight="medium">{s.label}</Text>}
              description={<Text type="supporting">{s.action}</Text>}
              endContent={
                <HStack gap={2}>
                  <Badge label={t.cv.effort[s.effort] ?? s.effort} />
                  <Badge label={`+${fmt(s.points_gain)}`} variant="success" />
                </HStack>
              }
            />
          ))}
        </List>
        {withExample?.example && (
          <VStack gap={2}>
            <Divider />
            <Text weight="medium">{`${t.cv.example}: ${withExample.label}`}</Text>
            <Text type="supporting" color="secondary">{`${t.cv.before}: ${withExample.example.original}`}</Text>
            <Text type="supporting">{`${t.cv.after}: ${withExample.example.suggested}`}</Text>
            {/\[N\]/.test(withExample.example.suggested) && (
              <Text type="supporting" color="secondary">
                {t.cv.placeholderNote}
              </Text>
            )}
          </VStack>
        )}
      </VStack>
    </Card>
  );
}

function Analysis({cv}: {cv: Cv}) {
  const a = cv.analyse;
  if (!a || a.score_ats == null) return null;
  const rapport = (a.rapport ?? {}) as {items?: Check[]; ats_view?: AtsView};
  const blocks = (a.blocs ?? {}) as Record<string, Block>;
  const plan = (a.plan ?? {}) as Plan;
  const lost = (a.points_perdus ?? []) as unknown as Check[];
  const label = a.label ? t.cv.labels[a.label] ?? cap(a.label) : scoreLevel(a.score_ats).label;

  return (
    <Grid columns={2} gap={4} align="start">
      <VStack gap={4}>
        <Card>
          <VStack gap={4}>
            <ScoreGauge label={t.score.ats} score={a.score_ats} size="lg" caption={label} />
            <VStack gap={3}>
              {BLOCK_ORDER.filter(b => blocks[b]).map(b => (
                <ProgressBar
                  key={b}
                  label={t.cv.blocks[b]}
                  value={blocks[b].earned}
                  max={blocks[b].max}
                  hasValueLabel
                  formatValueLabel={(v, m) => `${fmt(v)} / ${fmt(m)}`}
                  variant="neutral"
                />
              ))}
            </VStack>
            {plan.potential_label && (
              <Text type="supporting" color="secondary">
                {`${t.cv.potential(plan.potential_label)} ${plan.disclaimer || t.cv.potentialNote}`}
              </Text>
            )}
          </VStack>
        </Card>
        {rapport.ats_view && <AtsSees view={rapport.ats_view} />}
        {cv.competences.length > 0 && (
          <Card>
            <VStack gap={3}>
              <Heading level={2}>{t.cv.extractedSkills}</Heading>
              <HStack gap={2} wrap="wrap">
                {cv.competences.map(s => (
                  <SkillChip key={s} label={s} />
                ))}
              </HStack>
            </VStack>
          </Card>
        )}
      </VStack>
      <VStack gap={4}>
        <Checks lost={lost} all={rapport.items ?? []} />
        <PlanCard plan={plan} />
      </VStack>
    </Grid>
  );
}

export default function MyCvPage() {
  const showToast = useToast();
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [isAnalysing, setIsAnalysing] = useState(false);
  // The list (newest first) instead of GET /etudiant/cv, which answers 404 before the first
  // upload and would log a network error in the console.
  const cv = useApi<Cv | null>(async () => (await call(api.GET('/etudiant/cvs')))[0] ?? null);

  const analyse = async (id: number) => {
    setIsAnalysing(true);
    try {
      await call(api.POST('/etudiant/cv/{cv_id}/analyser', {params: {path: {cv_id: id}}}));
      await cv.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setIsAnalysing(false);
    }
  };

  const data = cv.data;
  const uploadButton = (
    <Button label={data ? t.cv.uploadNew : t.cv.upload} variant="primary" icon={<Icon icon="upload" size="sm" />} onClick={() => setIsUploadOpen(true)} />
  );

  let body;
  if (cv.isLoading && cv.data === undefined) body = <Loading />;
  else if (cv.error) body = <ErrorBanner error={cv.error} onRetry={() => void cv.reload()} />;
  else if (!data) body = <EmptyState title={t.cv.noneTitle} description={t.cv.noneText} actions={uploadButton} />;
  else
    body = (
      <VStack gap={4}>
        <AiUnavailableBanner ia={data.ia} />
        {!data.texte_extrait?.trim() && <Banner status="info" title={t.cv.noText} />}
        {(!data.analyse || data.analyse.score_ats == null) && data.texte_extrait?.trim() && (
          <HStack>
            <Button label={t.cv.reanalyse} isLoading={isAnalysing} onClick={() => void analyse(data.id)} />
          </HStack>
        )}
        <Analysis cv={data} />
      </VStack>
    );

  return (
    <VStack gap={5}>
      <PageHeader
        title={t.cv.title}
        description={
          data
            ? data.analyse?.date_analyse
              ? t.cv.analysed(data.nom_fichier, formatDateTime(data.analyse.date_analyse))
              : t.cv.imported(data.nom_fichier, formatDateTime(data.date_import))
            : undefined
        }
        actions={
          data && (
            <>
              <Button
                label={t.cv.download}
                onClick={() => openPdf(data.pdf_url).catch(e => showToast({body: (e as Error).message, type: 'error'}))}
              />
              {uploadButton}
            </>
          )
        }
      />
      {body}
      <UploadDialog isOpen={isUploadOpen} isReplacing={!!data} onOpenChange={setIsUploadOpen} onUploaded={() => void cv.reload()} />
    </VStack>
  );
}
