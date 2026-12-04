import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid, GridSpan} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Banner} from '@astryxdesign/core/Banner';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {FileInput} from '@astryxdesign/core/FileInput';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {Divider} from '@astryxdesign/core/Divider';
import {Icon} from '@astryxdesign/core/Icon';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {isPdf, openPdf} from '../../lib/pdf';
import {atsLevel} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ClampedText} from '../../components/ClampedText';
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

/** One row of "What the ATS sees": the field on the left, what was found on the right. */
function SeenRow({label, value}: {label: string; value: string}) {
  return (
    <VStack gap={3}>
      <Divider />
      <HStack gap={4} vAlign="start">
        <VStack width={96}>
          <Text color="secondary">{label}</Text>
        </VStack>
        <Text weight="medium">{value}</Text>
      </HStack>
    </VStack>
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
        <SeenRow label={t.cv.seen.name} value={view.name || t.cv.notFound} />
        <SeenRow label={t.cv.seen.email} value={view.email ? `${t.cv.found}: ${view.email}` : t.cv.notFound} />
        <SeenRow label={t.cv.seen.phone} value={view.phone ? `${t.cv.found}: ${view.phone}` : t.cv.notFound} />
        <SeenRow label={t.cv.seen.sections} value={t.cv.sectionsFound(sections.length, sections.map(cap).join(', '))} />
        <SeenRow label={t.cv.seen.entries} value={t.cv.entries(edu, view.experience_count ?? 0, view.project_count ?? 0)} />
        <SeenRow label={t.cv.seen.columns} value={String(view.columns ?? '–')} />
        <SeenRow label={t.cv.seen.pages} value={String(view.pages ?? '–')} />
      </VStack>
    </Card>
  );
}

/** One ATS check: points lost in a red pill, the title with its block, the evidence, the fix. */
function CheckRow({c}: {c: Check}) {
  const lostPts = c.max - c.earned;
  return (
    <VStack gap={4}>
      <Divider />
      <HStack gap={4} vAlign="start">
        <Badge
          label={lostPts > 0 ? `−${fmt(lostPts)}` : `${fmt(c.earned)}/${fmt(c.max)}`}
          variant={lostPts <= 0 ? 'green' : c.earned === 0 ? 'red' : 'yellow'}
        />
        <VStack gap={1}>
          <HStack gap={2} vAlign="center" wrap="wrap">
            <Text weight="semibold">{c.label}</Text>
            <Badge label={t.cv.blocks[c.block] ?? c.block} />
          </HStack>
          {c.evidence && <ClampedText text={`${t.cv.evidence}: ${c.evidence}`} lines={3} color="secondary" charsPerLine={70} />}
          {c.fix && (
            <Text display="block">
              <Text weight="semibold">{`${t.cv.fix}: `}</Text>
              {c.fix}
            </Text>
          )}
          {c.how_checked && (
            <Text type="supporting" color="secondary">
              {t.cv.checkedBy[c.how_checked] ?? c.how_checked}
            </Text>
          )}
        </VStack>
      </HStack>
    </VStack>
  );
}

function Checks({lost, all}: {lost: Check[]; all: Check[]}) {
  const [showAll, setShowAll] = useState(false);
  const rows = showAll ? all : lost;
  return (
    <Card>
      <VStack gap={4}>
        <HStack justify="between" vAlign="center">
          <Heading level={2}>{showAll ? t.cv.allChecks : t.cv.pointsLost}</Heading>
          {all.length > 0 && (
            <Button label={showAll ? t.cv.showLess : t.cv.showAll(all.length)} size="sm" onClick={() => setShowAll(s => !s)} />
          )}
        </HStack>
        {rows.length === 0 ? (
          <Text color="secondary">{t.cv.noPointsLost}</Text>
        ) : (
          rows.map(c => <CheckRow key={c.id} c={c} />)
        )}
      </VStack>
    </Card>
  );
}

/** A rewritten bullet: the [N] placeholders (numbers only the student knows) stand out in amber pills. */
function WithPlaceholders({text}: {text: string}) {
  const parts = text.split(/(\[N\])/);
  return (
    <Text display="block">
      {parts.map((p, i) => (p === '[N]' ? <Badge key={i} label="[N]" variant="yellow" /> : p))}
    </Text>
  );
}

function PlanCard({plan}: {plan: Plan}) {
  const steps = plan.steps ?? [];
  if (!steps.length) return null;
  const exampleIndex = steps.findIndex(s => s.example);
  const withExample = exampleIndex >= 0 ? steps[exampleIndex] : null;
  return (
    <Card>
      <VStack gap={4}>
        <VStack gap={1}>
          <HStack justify="between" vAlign="center" wrap="wrap">
            <Heading level={2}>{t.cv.plan}</Heading>
            {plan.potential_gain != null && (
              <Text size="xl" weight="bold" color="success">
                {t.cv.planGain(plan.potential_gain)}
              </Text>
            )}
          </HStack>
          <Text color="secondary">{t.cv.planText}</Text>
        </VStack>
        {steps.map((s, i) => (
          <VStack key={s.item_id} gap={3}>
            <Divider />
            <HStack gap={4} justify="between" vAlign="center">
              <VStack gap={1}>
                <Text weight="semibold">{`${i + 1}. ${s.label}`}</Text>
                <Text type="supporting" color="secondary">
                  {s.action}
                </Text>
              </VStack>
              <HStack gap={2} vAlign="center">
                <Badge label={t.cv.effort[s.effort] ?? s.effort} />
                <Badge label={`+${fmt(s.points_gain)}`} variant="green" />
              </HStack>
            </HStack>
          </VStack>
        ))}
        {withExample?.example && (
          <Card variant="muted">
            <VStack gap={2}>
              <Text weight="semibold">{t.cv.exampleFor(exampleIndex + 1)}</Text>
              <Text display="block" color="secondary" hasStrikethrough>
                {withExample.example.original}
              </Text>
              <WithPlaceholders text={withExample.example.suggested} />
              {/\[N\]/.test(withExample.example.suggested) && (
                <Text type="supporting" color="secondary">
                  {t.cv.placeholderNote}
                </Text>
              )}
            </VStack>
          </Card>
        )}
      </VStack>
    </Card>
  );
}

const BADGE_TONE = {success: 'green', warning: 'yellow', error: 'red', neutral: 'neutral', info: 'neutral'} as const;

/** The ATS score as the hero: 96 px number, "/100", the level in a colored pill, then the three blocks. */
function AtsScoreCard({score, label, blocks, plan}: {score: number; label: string; blocks: Record<string, Block>; plan: Plan}) {
  const tone = atsLevel(score).tone;
  return (
    <Card>
      <VStack gap={6}>
        <VStack gap={2}>
          <Text weight="semibold" color="secondary">
            {t.score.ats}
          </Text>
          <HStack gap={2} justify="between" vAlign="end" wrap="wrap">
            <HStack gap={2} vAlign="end">
              <Text type="display-1" hasTabularNumbers aria-label={`${t.score.ats}: ${Math.round(score)} / 100, ${label}`}>
                {String(Math.round(score))}
              </Text>
              <Text size="2xl" color="secondary">
                {t.score.outOf100}
              </Text>
            </HStack>
            <Badge label={label} variant={BADGE_TONE[tone]} />
          </HStack>
        </VStack>
        <VStack gap={4}>
          {BLOCK_ORDER.filter(b => blocks[b]).map(b => (
            <VStack key={b} gap={1}>
              <HStack justify="between">
                <Text weight="medium">{t.cv.blocks[b]}</Text>
                <Text weight="medium" hasTabularNumbers>{`${fmt(blocks[b].earned)} / ${fmt(blocks[b].max)}`}</Text>
              </HStack>
              <ProgressBar label={t.cv.blocks[b]} isLabelHidden value={blocks[b].earned} max={blocks[b].max} />
            </VStack>
          ))}
        </VStack>
        {plan.potential_label && (
          <Card variant="accent">
            <Text color="accent" weight="medium">
              {`${t.cv.potential(plan.potential_label)} ${plan.disclaimer || t.cv.potentialNote}`}
            </Text>
          </Card>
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
  const label = a.label ? t.cv.labels[a.label] ?? cap(a.label) : atsLevel(a.score_ats).label;

  return (
    <Grid columns={3} gap={6} align="start">
      <VStack gap={6}>
        <AtsScoreCard score={a.score_ats} label={label} blocks={blocks} plan={plan} />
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
      <GridSpan columns={2}>
        <VStack gap={6}>
          <Checks lost={lost} all={rapport.items ?? []} />
          <PlanCard plan={plan} />
        </VStack>
      </GridSpan>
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
  else {
    const aiAnswered = data.ia?.disponible !== false;
    body = (
      <VStack gap={4}>
        <AiUnavailableBanner ia={data.ia} />
        {/* the text comes from the AI module: when it did not answer, an empty text says nothing about a scan */}
        {aiAnswered && !data.texte_extrait?.trim() && <Banner status="info" title={t.cv.noText} />}
        {(!data.analyse || data.analyse.score_ats == null) && (!aiAnswered || data.texte_extrait?.trim()) && (
          <HStack>
            <Button label={t.cv.reanalyse} isLoading={isAnalysing} onClick={() => void analyse(data.id)} />
          </HStack>
        )}
        <Analysis cv={data} />
      </VStack>
    );
  }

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
