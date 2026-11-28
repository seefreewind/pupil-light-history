# POST_BENV_V1_SUPPLEMENTARY: source-author implementation; no full-cohort fit.
options(digits=17)
args <- commandArgs(trailingOnly=TRUE)
V <- normalizePath(args[1]); root <- normalizePath(file.path(V,'../..'))
O <- if(length(args)>1) normalizePath(args[2]) else file.path(V,'results')
code <- file.path(V,'literature/model_code/R')
source(file.path(code,'pupil_models.R'))
source(file.path(code,'model_fitting.R'))
source(file.path(code,'data_cleaning.R'))
p <- read.delim(file.path(root,'results/phase1/20261124T163650_766935/OOF_primary60.tsv'))
w <- read.delim(file.path(root,'data/derived/window_index.tsv'))
i <- match(p$row_id,w$row_id);stopifnot(!anyNA(i),length(i)==9338,identical(p$id,w$id[i]))
d <- data.frame(participant_id=p$id, row_id=p$row_id,sample_nr=p$sample_nr,fold=p$fold,age_years=w$age[i],m_edi_lux=w$Mel_EDI[i],pupil_diameter_mm=p$observed_mm,photopic_illuminance_lux=w$Mel_EDI[i])
# The last field is required only by the source summary helper and never used
# by the bounded fit. Substitute actual photopic values for accurate archived bins.
r <- read.csv(file.path(root,'data/raw/merged_data_incl.csv'),fileEncoding='latin1')
d$photopic_illuminance_lux <- r$phot_lux[d$row_id+1L]
stopifnot(length(unique(d$participant_id))==83,!anyDuplicated(d[c('participant_id','sample_nr')]),all(is.finite(d$m_edi_lux)))
pred <- rep(NA_real_,nrow(d));checks <- list();coefs <- list();allbins <- list();errors <- list()
for (fold in 1:10){
 tr <- d[d$fold != fold,];te <- d[d$fold == fold,]
 stopifnot(!length(intersect(tr$participant_id,te$participant_id)))
 bins <- summarise_participant_light_bins(tr)
 bins$outer_fold <- fold;allbins[[fold]]<-bins
 # Same source four-start rule and seed used for its first CV repetition.
 fit <- try(fit_bounded_model(bins,reduced=FALSE,n_starts=4L,seed=20260804L+100L+fold),silent=TRUE)
 if(inherits(fit,'try-error')){errors[[fold]] <- data.frame(fold=fold,reason=as.character(fit));next}
 z <- predict_bounded_melanopic(te$m_edi_lux,te$age_years,fit$coefficients)
 stopifnot(all(is.finite(z)))
 pred[d$fold == fold] <- z
 checks[[fold]] <- data.frame(fold=fold,train_people=length(unique(tr$participant_id)),test_people=length(unique(te$participant_id)),train_rows=nrow(tr),test_rows=nrow(te),training_bin_summaries=nrow(bins),person_overlap=0,optimizer_status=fit$optimizer_status,maximum_constraint=fit$maximum_constraint,objective=fit$objective)
 coefs[[fold]] <- data.frame(fold=fold,parameter=names(fit$coefficients),estimate=unname(fit$coefficients))
 cat('bounded fold',fold,'complete\n')
}
write.table(do.call(rbind,allbins),file.path(O,'BOUNDED_TRAINING_BIN_SUMMARIES.tsv'),sep='\t',row.names=FALSE,quote=FALSE)
if(length(errors)){
 write.table(do.call(rbind,errors),file.path(O,'BOUNDED_FIT_FAILURES.tsv'),sep='\t',row.names=FALSE,quote=TRUE)
 stop('Incomplete baseline; NOT_REPRODUCIBLE. No partial comparison permitted.')
}
stopifnot(all(is.finite(pred)))
out <- data.frame(analysis_status='POST_BENV_V1_SUPPLEMENTARY',id=d$participant_id,sample_nr=d$sample_nr,row_id=d$row_id,fold=d$fold,observed_mm=d$pupil_diameter_mm,pred_Bounded_mm=pred)
write.table(out,file.path(O,'OOF_BOUNDED_BASELINE.tsv'),sep='\t',row.names=FALSE,quote=FALSE)
write.table(do.call(rbind,checks),file.path(O,'BOUNDED_FOLD_CHECKS.tsv'),sep='\t',row.names=FALSE,quote=FALSE)
write.table(do.call(rbind,coefs),file.path(O,'BOUNDED_FOLD_COEFFICIENTS.tsv'),sep='\t',row.names=FALSE,quote=FALSE)
# Fresh source-executed numerical fixture uses arbitrary coefficients, never the
# published full-cohort coefficients, and validates an independent Python formula.
grid <- expand.grid(m_edi_lux=c(1,3,10,100,1000,10000,60000),age_years=c(18,30,45,65,87))
cf <- c(D_bright_30=1.8,A_30=5,beta_bright=-.02,beta_A=-.6,E50=20,gamma=.7)
grid$source_prediction <- predict_bounded_melanopic(grid$m_edi_lux,grid$age_years,cf)
write.table(grid,file.path(O,'BOUNDED_SOURCE_FORMULA_FIXTURE.tsv'),sep='\t',row.names=FALSE,quote=FALSE)
capture.output(sessionInfo(),file=file.path(O,'R_SESSION_INFO.txt'))
cat('BOUNDED_BASELINE_COMPLETE: 9338 finite original-fold predictions\n')
