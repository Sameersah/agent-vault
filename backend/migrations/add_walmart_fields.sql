-- Add Walmart-specific fields to products table
-- Run this migration to add the new Walmart fields to the existing products table

-- Add Walmart-specific fields
ALTER TABLE products ADD COLUMN IF NOT EXISTS walmart_item_id VARCHAR(255) UNIQUE;
ALTER TABLE products ADD COLUMN IF NOT EXISTS original_price FLOAT;
ALTER TABLE products ADD COLUMN IF NOT EXISTS brand VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS model VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS upc VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS image_url TEXT;
ALTER TABLE products ADD COLUMN IF NOT EXISTS thumbnail_url TEXT;
ALTER TABLE products ADD COLUMN IF NOT EXISTS customer_rating FLOAT DEFAULT 0.0;
ALTER TABLE products ADD COLUMN IF NOT EXISTS num_reviews INTEGER DEFAULT 0;
ALTER TABLE products ADD COLUMN IF NOT EXISTS availability BOOLEAN DEFAULT TRUE;
ALTER TABLE products ADD COLUMN IF NOT EXISTS shipping_info FLOAT DEFAULT 0.0;
ALTER TABLE products ADD COLUMN IF NOT EXISTS data_source VARCHAR(50) DEFAULT 'local';
ALTER TABLE products ADD COLUMN IF NOT EXISTS last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

-- Add additional Walmart fields for detailed products
ALTER TABLE products ADD COLUMN IF NOT EXISTS warranty TEXT;
ALTER TABLE products ADD COLUMN IF NOT EXISTS dimensions VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS weight VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS color VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS size VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS material VARCHAR(255);
ALTER TABLE products ADD COLUMN IF NOT EXISTS features TEXT; -- JSON string
ALTER TABLE products ADD COLUMN IF NOT EXISTS specifications TEXT; -- JSON string

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_products_walmart_item_id ON products(walmart_item_id);
CREATE INDEX IF NOT EXISTS idx_products_data_source ON products(data_source);
CREATE INDEX IF NOT EXISTS idx_products_brand ON products(brand);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_last_updated ON products(last_updated);

-- Update existing products to have 'local' as data_source
UPDATE products SET data_source = 'local' WHERE data_source IS NULL;
