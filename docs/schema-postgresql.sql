-- Schéma PostgreSQL de GestStock, généré depuis la migration Alembic initiale.
-- Source de vérité : backend/alembic/versions/. Ne pas éditer à la main.



CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);

CREATE TABLE public.audit_logs (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    store_id uuid,
    user_id uuid,
    action character varying(60) NOT NULL,
    entity character varying(40) NOT NULL,
    entity_id character varying(64),
    data json NOT NULL,
    created_at timestamp with time zone NOT NULL
);

CREATE TABLE public.categories (
    id uuid NOT NULL,
    store_id uuid NOT NULL,
    name character varying(100) NOT NULL,
    is_archived boolean NOT NULL,
    version integer NOT NULL,
    server_seq bigint NOT NULL,
    updated_at timestamp with time zone NOT NULL
);

CREATE TABLE public.organizations (
    id uuid NOT NULL,
    name character varying(150) NOT NULL,
    plan_id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL
);

CREATE TABLE public.payment_status_history (
    id uuid NOT NULL,
    sale_id uuid NOT NULL,
    from_status character varying(32) NOT NULL,
    to_status character varying(32) NOT NULL,
    payment_method character varying(32),
    user_id uuid NOT NULL,
    changed_at timestamp with time zone NOT NULL
);

CREATE TABLE public.products (
    id uuid NOT NULL,
    store_id uuid NOT NULL,
    category_id uuid,
    name character varying(150) NOT NULL,
    sku character varying(64) NOT NULL,
    barcode character varying(64),
    description text,
    purchase_price bigint NOT NULL,
    sale_price bigint NOT NULL,
    alert_threshold integer NOT NULL,
    quantity integer NOT NULL,
    is_archived boolean NOT NULL,
    version integer NOT NULL,
    server_seq bigint NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);

CREATE TABLE public.sale_items (
    id uuid NOT NULL,
    sale_id uuid NOT NULL,
    product_id uuid NOT NULL,
    product_name character varying(150) NOT NULL,
    unit_price bigint NOT NULL,
    quantity integer NOT NULL,
    line_total bigint NOT NULL
);

CREATE TABLE public.sales (
    id uuid NOT NULL,
    store_id uuid NOT NULL,
    reference character varying(40) NOT NULL,
    status character varying(32) NOT NULL,
    payment_status character varying(32) NOT NULL,
    payment_method character varying(32),
    total_amount bigint NOT NULL,
    user_id uuid NOT NULL,
    device_id character varying(64),
    occurred_at timestamp with time zone NOT NULL,
    paid_at timestamp with time zone,
    cancelled_at timestamp with time zone,
    cancelled_by uuid,
    cancel_reason character varying(255),
    version integer NOT NULL,
    server_seq bigint NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);

CREATE TABLE public.stock_movements (
    id uuid NOT NULL,
    store_id uuid NOT NULL,
    product_id uuid NOT NULL,
    type character varying(32) NOT NULL,
    quantity integer NOT NULL,
    reason character varying(255),
    sale_id uuid,
    user_id uuid NOT NULL,
    device_id character varying(64),
    occurred_at timestamp with time zone NOT NULL,
    created_at timestamp with time zone NOT NULL,
    server_seq bigint NOT NULL
);

CREATE TABLE public.store_memberships (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    store_id uuid NOT NULL,
    role character varying(32) NOT NULL,
    created_at timestamp with time zone NOT NULL
);

CREATE TABLE public.stores (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    name character varying(150) NOT NULL,
    address character varying(255),
    activity_category character varying(100),
    is_archived boolean NOT NULL,
    sync_counter bigint NOT NULL,
    created_at timestamp with time zone NOT NULL
);

CREATE TABLE public.subscription_plans (
    id uuid NOT NULL,
    code character varying(50) NOT NULL,
    name character varying(100) NOT NULL,
    max_stores integer NOT NULL,
    max_users_per_store integer NOT NULL,
    features json NOT NULL,
    is_default boolean NOT NULL,
    is_active boolean NOT NULL
);

CREATE TABLE public.sync_operations (
    id uuid NOT NULL,
    store_id uuid NOT NULL,
    user_id uuid NOT NULL,
    device_id character varying(64),
    op_type character varying(50) NOT NULL,
    payload json NOT NULL,
    status character varying(32) NOT NULL,
    result json NOT NULL,
    client_created_at timestamp with time zone,
    received_at timestamp with time zone NOT NULL
);

CREATE TABLE public.users (
    id uuid NOT NULL,
    organization_id uuid NOT NULL,
    email character varying(255),
    phone character varying(30),
    display_name character varying(100) NOT NULL,
    password_hash character varying(255) NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone NOT NULL
);

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.categories
    ADD CONSTRAINT categories_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.organizations
    ADD CONSTRAINT organizations_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.payment_status_history
    ADD CONSTRAINT payment_status_history_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.sale_items
    ADD CONSTRAINT sale_items_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.stock_movements
    ADD CONSTRAINT stock_movements_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.store_memberships
    ADD CONSTRAINT store_memberships_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.stores
    ADD CONSTRAINT stores_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.subscription_plans
    ADD CONSTRAINT subscription_plans_code_key UNIQUE (code);

ALTER TABLE ONLY public.subscription_plans
    ADD CONSTRAINT subscription_plans_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.sync_operations
    ADD CONSTRAINT sync_operations_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.categories
    ADD CONSTRAINT uq_category_store_name UNIQUE (store_id, name);

ALTER TABLE ONLY public.store_memberships
    ADD CONSTRAINT uq_membership_user_store UNIQUE (user_id, store_id);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT uq_product_store_barcode UNIQUE (store_id, barcode);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT uq_product_store_sku UNIQUE (store_id, sku);

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT uq_sale_store_reference UNIQUE (store_id, reference);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_phone_key UNIQUE (phone);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);

CREATE INDEX ix_audit_logs_created_at ON public.audit_logs USING btree (created_at);

CREATE INDEX ix_audit_logs_organization_id ON public.audit_logs USING btree (organization_id);

CREATE INDEX ix_audit_logs_store_id ON public.audit_logs USING btree (store_id);

CREATE INDEX ix_categories_server_seq ON public.categories USING btree (server_seq);

CREATE INDEX ix_categories_store_id ON public.categories USING btree (store_id);

CREATE INDEX ix_movement_store_product ON public.stock_movements USING btree (store_id, product_id);

CREATE INDEX ix_payment_status_history_sale_id ON public.payment_status_history USING btree (sale_id);

CREATE INDEX ix_products_server_seq ON public.products USING btree (server_seq);

CREATE INDEX ix_products_store_id ON public.products USING btree (store_id);

CREATE INDEX ix_sale_items_sale_id ON public.sale_items USING btree (sale_id);

CREATE INDEX ix_sales_occurred_at ON public.sales USING btree (occurred_at);

CREATE INDEX ix_sales_server_seq ON public.sales USING btree (server_seq);

CREATE INDEX ix_sales_store_id ON public.sales USING btree (store_id);

CREATE INDEX ix_stock_movements_server_seq ON public.stock_movements USING btree (server_seq);

CREATE INDEX ix_store_memberships_store_id ON public.store_memberships USING btree (store_id);

CREATE INDEX ix_store_memberships_user_id ON public.store_memberships USING btree (user_id);

CREATE INDEX ix_stores_organization_id ON public.stores USING btree (organization_id);

CREATE INDEX ix_sync_operations_store_id ON public.sync_operations USING btree (store_id);

CREATE INDEX ix_users_organization_id ON public.users USING btree (organization_id);

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id);

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_store_id_fkey FOREIGN KEY (store_id) REFERENCES public.stores(id);

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.categories
    ADD CONSTRAINT categories_store_id_fkey FOREIGN KEY (store_id) REFERENCES public.stores(id);

ALTER TABLE ONLY public.organizations
    ADD CONSTRAINT organizations_plan_id_fkey FOREIGN KEY (plan_id) REFERENCES public.subscription_plans(id);

ALTER TABLE ONLY public.payment_status_history
    ADD CONSTRAINT payment_status_history_sale_id_fkey FOREIGN KEY (sale_id) REFERENCES public.sales(id);

ALTER TABLE ONLY public.payment_status_history
    ADD CONSTRAINT payment_status_history_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.categories(id);

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_store_id_fkey FOREIGN KEY (store_id) REFERENCES public.stores(id);

ALTER TABLE ONLY public.sale_items
    ADD CONSTRAINT sale_items_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id);

ALTER TABLE ONLY public.sale_items
    ADD CONSTRAINT sale_items_sale_id_fkey FOREIGN KEY (sale_id) REFERENCES public.sales(id);

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_cancelled_by_fkey FOREIGN KEY (cancelled_by) REFERENCES public.users(id);

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_store_id_fkey FOREIGN KEY (store_id) REFERENCES public.stores(id);

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.stock_movements
    ADD CONSTRAINT stock_movements_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id);

ALTER TABLE ONLY public.stock_movements
    ADD CONSTRAINT stock_movements_sale_id_fkey FOREIGN KEY (sale_id) REFERENCES public.sales(id);

ALTER TABLE ONLY public.stock_movements
    ADD CONSTRAINT stock_movements_store_id_fkey FOREIGN KEY (store_id) REFERENCES public.stores(id);

ALTER TABLE ONLY public.stock_movements
    ADD CONSTRAINT stock_movements_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.store_memberships
    ADD CONSTRAINT store_memberships_store_id_fkey FOREIGN KEY (store_id) REFERENCES public.stores(id);

ALTER TABLE ONLY public.store_memberships
    ADD CONSTRAINT store_memberships_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.stores
    ADD CONSTRAINT stores_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id);

ALTER TABLE ONLY public.sync_operations
    ADD CONSTRAINT sync_operations_store_id_fkey FOREIGN KEY (store_id) REFERENCES public.stores(id);

ALTER TABLE ONLY public.sync_operations
    ADD CONSTRAINT sync_operations_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES public.organizations(id);


