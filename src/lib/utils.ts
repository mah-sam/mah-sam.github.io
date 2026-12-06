export function formatDate(date: Date): string {
  return new Intl.DateTimeFormat('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(date);
}

export function getReadingTime(content: string): string {
  const wordsPerMinute = 200;
  const words = content.trim().split(/\s+/).length;
  const minutes = Math.ceil(words / wordsPerMinute);
  return `${minutes} min read`;
}

export const SITE = {
  title: 'Mahmoud Sameh',
  description: 'Full-Stack & AI Engineer building production web, mobile, and LLM platforms (delvia.health, simak.ai, jiwarstays.com), with peer-reviewed research in computer vision and machine learning.',
  url: 'https://mahmoud-sameh.me',
  author: 'Mahmoud Sameh',
  email: 'hi@mahmoud-sameh.me',
  social: {
    github: 'https://github.com/mah-sam',
    linkedin: 'https://linkedin.com/in/mah-sam',
    twitter: 'https://twitter.com/mah_sam01',
    kaggle: 'https://www.kaggle.com/mah01sam',
  },
  analytics: {
    gtmId: 'GTM-5JWKJPT',
    gaId: 'G-9461TF3354',
  },
};
