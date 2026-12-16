import { DocStatusBadge } from "@/features/documentation/components/molecules/doc-status-badge";
import { DocBlock } from "@/features/documentation/components/organisms/doc-block";
import { DocPager } from "@/features/documentation/components/organisms/doc-pager";
import { DocShell } from "@/features/documentation/components/templates/doc-shell";
import type { IDocumentationViewModel } from "@/features/documentation/view-models/documentation-view-model";

interface IDocumentationPageProps {
  viewModel: IDocumentationViewModel;
}

export function DocumentationPage({ viewModel }: IDocumentationPageProps) {
  const { section, navigation, headings, searchIndex, previous, next } = viewModel;
  return (
    <DocShell
      navigation={navigation}
      headings={headings}
      searchIndex={searchIndex}
      activeSlug={section.slug}
    >
      <article className="mx-auto max-w-3xl">
        <header className="mb-10 space-y-3 border-b pb-8">
          <p className="text-primary m-0 text-sm font-bold tracking-[0.12em] uppercase">
            {viewModel.categoryTitle}
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="m-0">{section.title}</h1>
            {section.status ? <DocStatusBadge status={section.status} /> : null}
          </div>
          <p className="text-muted-foreground m-0 text-lg leading-relaxed">{section.summary}</p>
        </header>
        <div className="space-y-6">
          {section.blocks.map((block, index) => (
            <DocBlock key={`${section.slug}-${index}`} block={block} />
          ))}
        </div>
        <DocPager previous={previous} next={next} className="mt-16 border-t pt-8" />
      </article>
    </DocShell>
  );
}
