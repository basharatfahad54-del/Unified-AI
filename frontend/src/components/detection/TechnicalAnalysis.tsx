import clsx from 'clsx';
import { AlertTriangle, ListChecks, Quote, Repeat, Type } from 'lucide-react';
import type { TechnicalAnalysis as TechnicalAnalysisData } from '@/types';
import { num, pct } from '@/lib/detection';

interface TechnicalAnalysisProps {
  technical: Partial<TechnicalAnalysisData>;
}

interface Metric {
  label: string;
  value: string;
  definition: string;
  accent?: string;
}

export default function TechnicalAnalysis({ technical }: TechnicalAnalysisProps) {
  const metrics: Metric[] = [];

  if (technical.total_word_count !== undefined) {
    metrics.push({
      label: 'Total words',
      value: String(technical.total_word_count),
      definition: 'Whitespace-delimited word tokens detected in the text.',
    });
  }
  if (technical.unique_word_count !== undefined) {
    metrics.push({
      label: 'Unique words',
      value: String(technical.unique_word_count),
      definition: 'Distinct case-insensitive word tokens.',
    });
  }
  metrics.push({
    label: 'Vocabulary diversity',
    value:
      technical.vocabulary_diversity_percent === null || technical.vocabulary_diversity_percent === undefined
        ? 'Not available'
        : pct(technical.vocabulary_diversity_percent, 2),
    definition:
      technical.vocabulary_diversity_percent === null || technical.vocabulary_diversity_percent === undefined
        ? 'Requires at least 20 word tokens; marked unavailable when the sample is too short.'
        : `Unique words divided by total words (${technical.unique_word_count ?? 0} / ${technical.total_word_count ?? 0}).`,
  });
  if (technical.mean_sentence_length_words !== undefined) {
    metrics.push({
      label: 'Mean sentence length',
      value: `${num(technical.mean_sentence_length_words, 2)} words`,
      definition: 'Average word count across analyzed sentences.',
    });
  }
  if (technical.sentence_length_stdev_words !== undefined) {
    metrics.push({
      label: 'Sentence length SD',
      value: `${num(technical.sentence_length_stdev_words, 2)} words`,
      definition: 'Population standard deviation of sentence word counts.',
    });
  }
  if (technical.sentence_length_cv !== undefined) {
    metrics.push({
      label: 'Length variation (CV)',
      value: num(technical.sentence_length_cv, 3),
      definition: 'Standard deviation divided by mean sentence length. Near 0 means uniform sentence length.',
    });
  }
  if (technical.min_sentence_length_words !== undefined || technical.max_sentence_length_words !== undefined) {
    metrics.push({
      label: 'Shortest / longest',
      value: `${technical.min_sentence_length_words ?? 0} / ${technical.max_sentence_length_words ?? 0} words`,
      definition: 'Minimum and maximum sentence word counts.',
    });
  }
  if (technical.mean_paragraph_length_words !== undefined) {
    metrics.push({
      label: 'Mean paragraph length',
      value: `${num(technical.mean_paragraph_length_words, 2)} words`,
      definition: 'Total words divided by the number of paragraphs.',
    });
  }

  const punctuation = [
    ['Commas', technical.comma_count],
    ['Questions', technical.question_count],
    ['Exclamations', technical.exclamation_count],
    ['Em dashes', technical.em_dash_count],
    ['Double hyphens', technical.double_hyphen_count],
  ].filter(([, value]) => value !== undefined) as Array<[string, number]>;

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--panel-soft)] p-4">
        <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-[var(--muted)]">
          <ListChecks size={14} className="text-violet-300" /> Surface metrics
        </div>
        <p className="text-[0.72rem] leading-relaxed text-[var(--faint)]">
          Every number below is computed directly from the submitted text. Values that require more data are marked
          unavailable rather than estimated.
        </p>
      </div>

      <div className="grid gap-2.5 sm:grid-cols-2">
        {metrics.map((metric) => (
          <div
            key={metric.label}
            className="rounded-xl border border-[var(--border)] bg-black/20 p-3.5"
            title={metric.definition}
          >
            <div className="text-[0.64rem] font-semibold uppercase tracking-[0.16em] text-[var(--faint)]">
              {metric.label}
            </div>
            <div
              className={clsx(
                'mt-1 font-semibold text-white',
                metric.value === 'Not available' ? 'text-sm text-[var(--muted)]' : 'text-lg',
              )}
            >
              {metric.value}
            </div>
            <div className="mt-1 text-[0.7rem] leading-snug text-[var(--muted)]">{metric.definition}</div>
          </div>
        ))}
      </div>

      {punctuation.length ? (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--panel-soft)] p-4">
          <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-[var(--muted)]">
            <Type size={14} className="text-cyan-300" /> Punctuation counts
          </div>
          <div className="flex flex-wrap gap-2">
            {punctuation.map(([label, value]) => (
              <span key={label} className="chip">
                {label}
                <span className="font-semibold text-white">{value}</span>
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="grid gap-3 lg:grid-cols-2">
        <RepeatCard
          title="Repeated 2–3 word phrases"
          icon={<Repeat size={14} className="text-violet-300" />}
          empty="No phrase of 2–3 words repeats in this text."
          items={(technical.repeated_phrases || []).map((item) => ({
            label: item.phrase,
            value: `${item.count}×`,
          }))}
        />
        <RepeatCard
          title="Tracked transitions"
          icon={<Quote size={14} className="text-cyan-300" />}
          empty="None of the tracked transition words were found."
          items={(technical.repeated_transitions || []).map((item) => ({
            label: item.transition,
            value: `${item.count}×`,
          }))}
        />
        <RepeatCard
          title="Repeated sentence openers"
          icon={<Type size={14} className="text-amber-200" />}
          empty="No opener word occurs in two or more sentences."
          items={(technical.repeated_sentence_openers || []).map((item) => ({
            label: item.word,
            value: `${item.count}×`,
          }))}
        />
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--panel-soft)] p-4">
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-[var(--muted)]">
            <AlertTriangle size={14} className="text-rose-300" /> Reading these metrics
          </div>
          <p className="text-[0.74rem] leading-relaxed text-[var(--muted)]">
            Technical metrics describe surface-level text properties only. Uniform sentence length or repeated phrases
            can be a style choice; they do not constitute evidence of authorship by themselves.
          </p>
        </div>
      </div>
    </div>
  );
}

function RepeatCard({
  title,
  icon,
  items,
  empty,
}: {
  title: string;
  icon: React.ReactNode;
  items: Array<{ label: string; value: string }>;
  empty: string;
}) {
  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--panel-soft)] p-4">
      <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-[var(--muted)]">
        {icon} {title}
      </div>
      {items.length ? (
        <div className="flex flex-wrap gap-1.5">
          {items.map((item) => (
            <span key={`${item.label}-${item.value}`} className="chip normal-case">
              {item.label}
              <span className="font-semibold text-white">{item.value}</span>
            </span>
          ))}
        </div>
      ) : (
        <p className="text-[0.74rem] text-[var(--faint)]">{empty}</p>
      )}
    </div>
  );
}
