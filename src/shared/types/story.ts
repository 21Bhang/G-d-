/** Story types for African Storybook corpus */

export interface Story {
  id: string;
  title: {
    nuer: string;
    english: string;
  };
  level: number;
  pages: StoryPage[];
  metadata?: {
    source: string;
    license: string;
    author?: string;
  };
}

export interface StoryPage {
  pageNumber: number;
  nuer: string;
  english: string;
  imageUrl?: string;
}

export interface StoryCollection {
  stories: Story[];
  totalStories: number;
  levels: number[];
}
